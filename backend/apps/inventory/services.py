"""Catalog writes and manual stock adjustments.

Category create, product create, and product update require ``Idempotency-Key``.
That matches the salary and expense command policy and is stricter than a
reads-only interpretation of the inventory section. Adjustment also requires
the key.

``mutate()`` reloads the actor, the active ``finance`` entitlement, and the
live permission. The feature catalog has no separate inventory code. The
A purchase must send ``unit_cost``. That cost is stored on the movement and
replaces ``current_unit_cost`` and ``default_unit_cost``. Other manual types
reject a unit cost and copy the locked catalog cost. There is no
weighted-average update.

The product row is locked before the on-hand sum is checked and the movement
is inserted. A negative result is rejected. ``SALE`` and ``SALE_RETURN`` are
not manual types, and reversal links are not accepted.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any
from uuid import UUID

from django.db import DatabaseError, IntegrityError, connection, transaction
from django.db.models import Sum
from django.http import Http404
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.audit.services import write_tenant_audit
from apps.cashbook.selectors import holds_protected_role
from apps.cashbook.services import revalidate_cash_actor
from apps.common.codes import SKU_CODE, resolve_code
from apps.common.finance.money import parse_money
from apps.inventory.models import Product, ProductCategory, StockMovement
from apps.inventory.normalization import canonical_category_name, canonical_display_name
from apps.inventory.quantities import parse_quantity
from apps.inventory.selectors import get_product, with_quantity_on_hand
from apps.sales.models import RetailSaleLine
from apps.tenants.models import Gym, GymMembership

_POSITIVE = frozenset({StockMovement.Type.OPENING, StockMovement.Type.PURCHASE})
_NEGATIVE = frozenset({StockMovement.Type.DAMAGE, StockMovement.Type.LOSS})
_MANUAL = (
    _POSITIVE
    | _NEGATIVE
    | frozenset({StockMovement.Type.ADJUSTMENT, StockMovement.Type.CORRECTION})
)


def category_route() -> str:
    return "/api/v1/product-categories/"


def category_detail_route(*, category_id: UUID) -> str:
    return f"/api/v1/product-categories/{category_id}/"


def product_route(*, product_id: UUID | None) -> str:
    if product_id is None:
        return "/api/v1/products/"
    return f"/api/v1/products/{product_id}/"


def adjust_route() -> str:
    return "/api/v1/stock-movements/adjust/"


def create_category(
    *,
    gym: Gym,
    actor: GymMembership,
    fields: dict[str, Any],
    request_id: str,
    ip_address: str | None,
    user_agent: str,
) -> ProductCategory:
    gym, actor = revalidate_cash_actor(
        gym_id=gym.id,
        membership_id=actor.id,
        permission_code="inventory.manage",
    )
    display, normalized = canonical_category_name(str(fields["name"]))
    code = resolve_code(
        str(fields.get("code") or ""),
        ProductCategory.objects.filter(gym=gym).values_list("code", flat=True),
        display,
        prefix="CATEGORY",
    )
    active = bool(fields.get("is_active", True))
    archived_at = None if active else timezone.now()
    archived_by = None if active else actor.id
    try:
        category = ProductCategory.objects.create(
            gym=gym,
            code=code,
            name=display,
            normalized_name=normalized,
            is_active=active,
            archived_at=archived_at,
            archived_by_membership_id=archived_by,
            created_by_membership_id=actor.id,
            updated_by_membership_id=actor.id,
        )
    except IntegrityError as exc:
        raise _category_conflict(exc) from exc
    _audit(
        gym=gym,
        actor=actor,
        action="PRODUCT_CATEGORY_CREATED",
        target_type="ProductCategory",
        target_id=category.id,
        new_values={
            "code": category.code,
            "name": category.name,
            "is_active": category.is_active,
        },
        request_id=request_id,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    return category


def create_product(
    *,
    gym: Gym,
    actor: GymMembership,
    fields: dict[str, Any],
    request_id: str,
    ip_address: str | None,
    user_agent: str,
) -> Product:
    gym, actor = revalidate_cash_actor(
        gym_id=gym.id,
        membership_id=actor.id,
        permission_code="inventory.manage",
    )
    image_asset_id = _product_image_id(gym, fields.get("image_asset_id"))
    category = _category(gym_id=gym.id, category_id=fields["category_id"])
    name = canonical_display_name(str(fields["name"]))
    sku = resolve_code(
        str(fields.get("sku") or ""),
        Product.objects.filter(gym=gym).values_list("sku", flat=True),
        name,
        prefix="SKU",
        pattern=SKU_CODE,
    )
    active = bool(fields.get("is_active", True))
    try:
        product = Product.objects.create(
            gym=gym,
            category=category,
            sku=sku,
            barcode=fields.get("barcode"),
            name=name,
            unit=str(fields["unit"]),
            sale_price=parse_money(fields["sale_price"]),
            current_unit_cost=parse_money(fields["current_unit_cost"]),
            default_unit_cost=parse_money(fields["default_unit_cost"]),
            low_stock_threshold=parse_quantity(fields["low_stock_threshold"]),
            image_asset_id=image_asset_id,
            is_active=active,
            archived_at=None if active else timezone.now(),
            archived_by_membership_id=None if active else actor.id,
            created_by_membership_id=actor.id,
            updated_by_membership_id=actor.id,
        )
    except IntegrityError as exc:
        raise _product_conflict(exc) from exc
    _audit(
        gym=gym,
        actor=actor,
        action="PRODUCT_CREATED",
        target_type="Product",
        target_id=product.id,
        new_values=_product_audit(product),
        request_id=request_id,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    return get_product(gym_id=gym.id, product_id=product.id)


def _require_owner(actor: GymMembership) -> None:
    if not holds_protected_role(
        gym_id=actor.gym_id,
        membership_id=actor.id,
        role_key="OWNER",
    ):
        raise PermissionDenied()


def delete_category(
    *,
    gym: Gym,
    actor: GymMembership,
    category_id: UUID,
    request_id: str,
    ip_address: str | None,
    user_agent: str,
) -> UUID:
    gym, actor = revalidate_cash_actor(
        gym_id=gym.id,
        membership_id=actor.id,
        permission_code="inventory.manage",
    )
    _require_owner(actor)
    category = (
        ProductCategory.objects.select_for_update().filter(gym_id=gym.id, id=category_id).first()
    )
    if category is None:
        raise Http404
    if Product.objects.filter(gym_id=gym.id, category_id=category.id).exists():
        raise ValidationError({"name": ["Delete the products in this category first."]})
    removed_id = category.id
    snapshot = {"code": category.code, "name": category.name, "is_active": category.is_active}
    # A savepoint keeps a trigger or foreign-key failure inside this command
    # transaction so the API can return the products-first message.
    try:
        with transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute(
                    "DELETE FROM inventory_product_category WHERE gym_id = %s AND id = %s",
                    [gym.id, removed_id],
                )
                if cursor.rowcount != 1:
                    raise Http404
    except (IntegrityError, DatabaseError) as exc:
        message = str(exc)
        if "category_guard" in message:
            raise ValidationError(
                {"name": ["This category could not be deleted. Try again after the update."]}
            ) from exc
        raise ValidationError({"name": ["Delete the products in this category first."]}) from exc
    _audit(
        gym=gym,
        actor=actor,
        action="PRODUCT_CATEGORY_DELETED",
        target_type="ProductCategory",
        target_id=removed_id,
        old_values=snapshot,
        new_values={"deleted": True},
        request_id=request_id,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    return removed_id


def delete_product(
    *,
    gym: Gym,
    actor: GymMembership,
    product_id: UUID,
    request_id: str,
    ip_address: str | None,
    user_agent: str,
) -> UUID:
    """Remove the catalog row. Sale snapshots and stock rows stay."""

    gym, actor = revalidate_cash_actor(
        gym_id=gym.id,
        membership_id=actor.id,
        permission_code="inventory.manage",
    )
    product = Product.objects.select_for_update().filter(gym_id=gym.id, id=product_id).first()
    if product is None:
        raise Http404
    owner = holds_protected_role(
        gym_id=actor.gym_id,
        membership_id=actor.id,
        role_key="OWNER",
    )
    if not owner and _product_has_stock_or_sales(gym_id=gym.id, product_id=product.id):
        raise PermissionDenied()
    removed_id = product.id
    before = _product_audit(product)
    # Django's RESTRICT collector would stop before the database trigger
    # can detach sale lines and stock movements.
    with connection.cursor() as cursor:
        cursor.execute(
            "DELETE FROM inventory_product WHERE gym_id = %s AND id = %s",
            [gym.id, removed_id],
        )
        if cursor.rowcount != 1:
            raise Http404
    _audit(
        gym=gym,
        actor=actor,
        action="PRODUCT_DELETED",
        target_type="Product",
        target_id=removed_id,
        old_values=before,
        new_values={"deleted": True},
        request_id=request_id,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    return removed_id


def update_product(
    *,
    gym: Gym,
    actor: GymMembership,
    product_id: UUID,
    fields: dict[str, Any],
    request_id: str,
    ip_address: str | None,
    user_agent: str,
) -> Product:
    gym, actor = revalidate_cash_actor(
        gym_id=gym.id,
        membership_id=actor.id,
        permission_code="inventory.manage",
    )
    product = Product.objects.select_for_update().filter(gym_id=gym.id, id=product_id).first()
    if product is None:
        raise Http404
    before = _product_audit(product)
    if "category_id" in fields:
        product.category = _category(gym_id=gym.id, category_id=fields["category_id"])
    if "sku" in fields:
        product.sku = str(fields["sku"])
    if "barcode" in fields:
        product.barcode = fields["barcode"]
    if "name" in fields:
        product.name = canonical_display_name(str(fields["name"]))
    if "unit" in fields:
        product.unit = str(fields["unit"])
    if "sale_price" in fields:
        product.sale_price = parse_money(fields["sale_price"])
    if "current_unit_cost" in fields:
        product.current_unit_cost = parse_money(fields["current_unit_cost"])
    if "default_unit_cost" in fields:
        product.default_unit_cost = parse_money(fields["default_unit_cost"])
    if "low_stock_threshold" in fields:
        product.low_stock_threshold = parse_quantity(fields["low_stock_threshold"])
    if "image_asset_id" in fields:
        product.image_asset_id = _product_image_id(
            gym, fields["image_asset_id"], product_id=product.id
        )
    if "is_active" in fields:
        _apply_active(product, active=bool(fields["is_active"]), actor_id=actor.id)
    product.updated_by_membership_id = actor.id
    try:
        product.save()
    except IntegrityError as exc:
        raise _product_conflict(exc) from exc
    _audit(
        gym=gym,
        actor=actor,
        action="PRODUCT_UPDATED",
        target_type="Product",
        target_id=product.id,
        old_values=before,
        new_values=_product_audit(product),
        request_id=request_id,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    return get_product(gym_id=gym.id, product_id=product.id)


def adjust_stock(
    *,
    gym: Gym,
    actor: GymMembership,
    fields: dict[str, Any],
    request_id: str,
    ip_address: str | None,
    user_agent: str,
) -> tuple[StockMovement, Product]:
    gym, actor = revalidate_cash_actor(
        gym_id=gym.id,
        membership_id=actor.id,
        permission_code="inventory.adjust",
    )
    movement_type = str(fields["movement_type"])
    if movement_type not in _MANUAL:
        raise ValidationError({"movement_type": ["This movement type cannot be posted manually."]})
    quantity = parse_quantity(fields["quantity"], nonzero=True)
    _require_sign(movement_type=movement_type, quantity=quantity)
    reason = str(fields["reason"]).strip()
    if reason == "":
        raise ValidationError({"reason": ["Enter an explanation."]})
    product = (
        Product.objects.select_for_update().filter(gym_id=gym.id, id=fields["product_id"]).first()
    )
    if product is None:
        raise Http404
    on_hand = _on_hand(gym_id=gym.id, product_id=product.id)
    if on_hand + quantity < 0:
        raise ValidationError({"quantity": ["Resulting stock cannot be negative."]})
    if movement_type == StockMovement.Type.PURCHASE:
        if "unit_cost" not in fields:
            raise ValidationError({"unit_cost": ["Enter the purchase unit cost."]})
        snapshot = parse_money(fields["unit_cost"])
        product.current_unit_cost = snapshot
        product.default_unit_cost = snapshot
        product.updated_by_membership_id = actor.id
        product.save()
    elif "unit_cost" in fields:
        raise ValidationError({"unit_cost": ["Only a purchase records a unit cost."]})
    else:
        snapshot = parse_money(product.current_unit_cost)
    movement = StockMovement.objects.create(
        gym=gym,
        product=product,
        quantity=quantity,
        movement_type=movement_type,
        unit_cost_snapshot=snapshot,
        reason=reason,
        business_date=fields["business_date"],
        reverses_movement=None,
        created_by_membership_id=actor.id,
    )
    _audit(
        gym=gym,
        actor=actor,
        action="STOCK_ADJUSTED",
        target_type="StockMovement",
        target_id=movement.id,
        new_values={
            "product_id": str(product.id),
            "movement_type": movement.movement_type,
            "quantity": format(quantity, "f"),
            "unit_cost_snapshot": format(snapshot, "f"),
            "business_date": movement.business_date.isoformat(),
            "current_unit_cost": format(snapshot, "f"),
        },
        request_id=request_id,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    return movement, get_product(gym_id=gym.id, product_id=product.id)


def post_sale_movement(
    *,
    gym: Gym,
    actor: GymMembership,
    product: Product,
    line: RetailSaleLine,
    business_date: Any,
) -> StockMovement:
    """Append one negative ``SALE`` movement for a locked retail line.

    The public adjustment command still rejects ``SALE``, ``SALE_RETURN``, and
    reversal links. The caller must already be inside a transaction and should
    lock products in id order before calling this helper.
    """

    if not connection.in_atomic_block:
        raise RuntimeError("A sale movement requires an active transaction.")
    if line.gym_id != gym.id or product.gym_id != gym.id or line.product_id != product.id:
        raise ValidationError({"lines": ["Select a product of this gym."]})
    quantity = -parse_quantity(line.quantity)
    if quantity >= 0:
        raise ValidationError({"quantity": ["A sale movement must reduce stock."]})
    locked = Product.objects.select_for_update().filter(gym_id=gym.id, id=product.id).first()
    if locked is None:
        raise Http404
    on_hand = _on_hand(gym_id=gym.id, product_id=locked.id)
    if on_hand + quantity < 0:
        raise ValidationError({"quantity": ["Available stock is not enough for this sale."]})
    snapshot = parse_money(locked.current_unit_cost)
    if snapshot != parse_money(line.unit_cost_snapshot):
        raise ValidationError({"lines": ["The product price or cost changed since submission."]})
    return StockMovement.objects.create(
        gym=gym,
        product=locked,
        quantity=quantity,
        movement_type=StockMovement.Type.SALE,
        unit_cost_snapshot=snapshot,
        reason="",
        business_date=business_date,
        reverses_movement=None,
        retail_sale_line=line,
        created_by_membership_id=actor.id,
    )


def post_sale_return(
    *,
    gym: Gym,
    actor: GymMembership,
    product: Product | None,
    line: RetailSaleLine,
    original: StockMovement,
    business_date: Any,
    reason: str,
    quantity: Decimal | None = None,
) -> StockMovement:
    """Append one positive ``SALE_RETURN`` for a locked original sale movement.

    The public adjustment command still rejects ``SALE`` and ``SALE_RETURN``.
    The caller locks the product and the original movement before this insert.
    The original movement is not updated. Omit ``quantity`` to restore the
    whole sold quantity. A smaller quantity is one partial return. The original
    movement stays the full negative sale quantity.
    """

    if not connection.in_atomic_block:
        raise RuntimeError("A sale return requires an active transaction.")
    if product is None:
        catalog_matches = line.product_id is None and original.product_id is None
    else:
        catalog_matches = (
            product.gym_id == gym.id
            and line.product_id == product.id
            and original.product_id == product.id
        )
    if (
        line.gym_id != gym.id
        or original.gym_id != gym.id
        or not catalog_matches
        or original.retail_sale_line_id != line.id
        or original.movement_type != StockMovement.Type.SALE
        or original.reverses_movement_id is not None
    ):
        raise ValidationError({"lines": ["The sale movement does not match this line."]})
    sold = parse_quantity(line.quantity)
    returned = sold if quantity is None else parse_quantity(quantity)
    if sold <= 0 or returned <= 0 or returned > sold or parse_quantity(original.quantity) != -sold:
        raise ValidationError({"quantity": ["A sale return must restore sold quantity."]})
    snapshot = parse_money(line.unit_cost_snapshot)
    if snapshot != parse_money(original.unit_cost_snapshot):
        raise ValidationError({"lines": ["The sale return must keep the sold unit cost."]})
    return StockMovement.objects.create(
        gym=gym,
        product=product,
        quantity=returned,
        movement_type=StockMovement.Type.SALE_RETURN,
        unit_cost_snapshot=snapshot,
        reason=reason,
        business_date=business_date,
        reverses_movement=original,
        retail_sale_line=line,
        created_by_membership_id=actor.id,
    )


def _category(*, gym_id: UUID, category_id: UUID) -> ProductCategory:
    category = ProductCategory.objects.filter(gym_id=gym_id, id=category_id).first()
    if category is None:
        raise Http404
    return category


def _product_has_stock_or_sales(*, gym_id: UUID, product_id: UUID) -> bool:
    """True when the shelf still holds stock or a posted sale remains."""

    row = with_quantity_on_hand(
        Product.objects.filter(gym_id=gym_id, id=product_id),
        gym_id=gym_id,
    ).first()
    if row is None:
        return False
    on_hand = getattr(row, "quantity_on_hand", None) or Decimal("0")
    sold = getattr(row, "sold_quantity", None) or Decimal("0")
    return on_hand > 0 or sold > 0


def _on_hand(*, gym_id: UUID, product_id: UUID) -> Decimal:
    total = StockMovement.objects.filter(gym_id=gym_id, product_id=product_id).aggregate(
        total=Sum("quantity")
    )["total"]
    if total is None:
        return Decimal("0.00")
    return parse_quantity(total)


def _require_sign(*, movement_type: str, quantity: Decimal) -> None:
    if movement_type in _POSITIVE and quantity <= 0:
        raise ValidationError({"quantity": ["Enter a positive quantity."]})
    if movement_type in _NEGATIVE and quantity >= 0:
        raise ValidationError({"quantity": ["Enter a negative quantity."]})


def _apply_active(product: Product, *, active: bool, actor_id: UUID) -> None:
    product.is_active = active
    if active:
        product.archived_at = None
        product.archived_by_membership_id = None
        return
    if product.archived_at is None:
        product.archived_at = timezone.now()
    product.archived_by_membership_id = actor_id


def _product_audit(product: Product) -> dict[str, object]:
    return {
        "sku": product.sku,
        "barcode": product.barcode,
        "name": product.name,
        "category_id": str(product.category_id),
        "unit": product.unit,
        "sale_price": format(parse_money(product.sale_price), "f"),
        "current_unit_cost": format(parse_money(product.current_unit_cost), "f"),
        "default_unit_cost": format(parse_money(product.default_unit_cost), "f"),
        "low_stock_threshold": format(parse_quantity(product.low_stock_threshold), "f"),
        "image_asset_id": (None if product.image_asset_id is None else str(product.image_asset_id)),
        "is_active": product.is_active,
    }


def _constraint_name(exc: IntegrityError) -> str:
    cause = exc.__cause__
    diag = getattr(cause, "diag", None)
    if diag is None:
        return ""
    return str(getattr(diag, "constraint_name", "") or "")


def _category_conflict(exc: IntegrityError) -> ValidationError:
    field = "name" if "name" in _constraint_name(exc) else "code"
    return ValidationError({field: ["A category with this code or name already exists."]})


def _product_conflict(exc: IntegrityError) -> ValidationError:
    name = _constraint_name(exc)
    if "image" in name:
        return ValidationError({"image_asset_id": ["This image is already on another product."]})
    field = "barcode" if "barcode" in name else "sku"
    return ValidationError({field: ["A product with this SKU or barcode already exists."]})


def _product_image_id(gym: Gym, asset_id: object, *, product_id: UUID | None = None) -> UUID | None:
    if asset_id is None:
        return None
    if not isinstance(asset_id, UUID):
        raise ValidationError(
            {"image_asset_id": ["Choose a product image that finished uploading."]}
        )
    from apps.files.constants import GYM_OWNER, PRODUCT_IMAGE_PURPOSE
    from apps.files.models import FileAsset

    asset = FileAsset.objects.filter(gym_id=gym.id, id=asset_id).first()
    if (
        asset is None
        or asset.purpose != PRODUCT_IMAGE_PURPOSE
        or asset.owner_type != GYM_OWNER
        or asset.owner_id != gym.id
        or asset.scan_status != FileAsset.ScanStatus.CLEAN
        or asset.retention_status != FileAsset.RetentionStatus.ACTIVE
    ):
        raise ValidationError(
            {"image_asset_id": ["Choose a product image that finished uploading."]}
        )
    taken = Product.objects.filter(gym_id=gym.id, image_asset_id=asset.id)
    if product_id is not None:
        taken = taken.exclude(id=product_id)
    if taken.exists():
        raise ValidationError({"image_asset_id": ["This image is already on another product."]})
    return asset.id


def _audit(
    *,
    gym: Gym,
    actor: GymMembership,
    action: str,
    target_type: str,
    target_id: UUID,
    new_values: dict[str, object],
    request_id: str,
    ip_address: str | None,
    user_agent: str,
    old_values: dict[str, object] | None = None,
) -> None:
    write_tenant_audit(
        gym=gym,
        actor_user=actor.user,
        actor_membership_id=actor.id,
        action=action,
        module="inventory",
        target_type=target_type,
        target_id=target_id,
        request_id=request_id,
        old_values=old_values,
        new_values=new_values,
        ip_address=ip_address,
        user_agent=user_agent,
    )
