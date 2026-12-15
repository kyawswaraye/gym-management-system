"use client";
import { useTx } from "@/i18n/use-tx";

import {
  useState,
  type FormEvent,
  type InputHTMLAttributes,
  type ReactNode,
  type SelectHTMLAttributes,
} from "react";

import { FormDialog } from "@/components/form-dialog";
import { formatAppDate } from "@/lib/date";
import { actionButtonClass } from "@/lib/ui/action-button";
import { DigitInput } from "@/lib/ui/digit-input";
import { englishDigitsModeFromInput } from "@/lib/ui/english-digits";
import { IdentifierValue } from "@/lib/ui/identifier";

export function Alert({ message }: { message: string }) {
  const tx = useTx();
  if (!message) return null;
  return (
    <p className="error" role="alert">
      {tx(message)}
    </p>
  );
}

export function Loading({ label }: { label: string }) {
  const tx = useTx();
  return (
    <p className="muted" role="status">
      {tx(label)}
    </p>
  );
}

export function Empty({ label }: { label: string }) {
  const tx = useTx();
  return <p className="muted">{tx(label)}</p>;
}

export function StatusText({ status }: { status: string }) {
  const tx = useTx();
  return (
    <span className="rounded bg-slate-100 px-2 py-1 text-xs font-semibold">
      {tx(status)}
    </span>
  );
}

export function CursorControls({
  pending,
  index,
  hasMore,
  bounded,
  onPrevious,
  onNext,
}: {
  pending: boolean;
  index: number;
  hasMore: boolean;
  bounded: boolean;
  onPrevious: () => void;
  onNext: () => void;
}) {
  const tx = useTx();
  const showPrevious = index > 0;
  const showNext = hasMore;
  if (!showPrevious && !showNext && !bounded) return null;

  return (
    <nav aria-label={tx("Pagination")} className="list-pager">
      <p className="list-pager-status">
        {tx("Page {page}", { page: index + 1 })}
      </p>
      <div className="list-pager-actions">
        <button
          className="button button-view"
          disabled={pending || !showPrevious}
          onClick={onPrevious}
          type="button"
        >
          <span aria-hidden="true">←</span>
          {tx("Previous page")}
        </button>
        <button
          className="button button-view"
          disabled={pending || !showNext}
          onClick={onNext}
          type="button"
        >
          {tx("Next page")}
          <span aria-hidden="true">→</span>
        </button>
      </div>
      {bounded ? (
        <p className="list-pager-note">
          {tx("Refine the filters to see older rows.")}
        </p>
      ) : null}
    </nav>
  );
}

export function SortHeading({
  label,
  active,
  direction,
  hint,
  onSort,
  align = "left",
  disabled = false,
}: {
  label: string;
  active: boolean;
  direction: "asc" | "desc";
  hint: string;
  onSort: () => void;
  align?: "left" | "right";
  disabled?: boolean;
}) {
  const tx = useTx();
  return (
    <button
      className={`inline-flex w-full items-center gap-1.5 text-xs font-semibold text-slate-600 enabled:hover:text-slate-900 disabled:cursor-not-allowed disabled:opacity-50 ${align === "right" ? "justify-end" : "justify-start"}`}
      disabled={disabled}
      onClick={onSort}
      type="button"
    >
      {tx(label)}
      <span
        aria-hidden="true"
        className="inline-flex flex-col text-[10px] leading-none"
      >
        <span
          className={
            active && direction === "asc" ? "text-slate-900" : "text-slate-300"
          }
        >
          ▲
        </span>
        <span
          className={
            active && direction === "desc" ? "text-slate-900" : "text-slate-300"
          }
        >
          ▼
        </span>
      </span>
      <span className="sr-only">{tx(hint)}</span>
    </button>
  );
}

export function Field({
  label,
  error,
  required = false,
  children,
}: {
  label: string;
  error?: string | undefined;
  required?: boolean;
  children: ReactNode;
}) {
  const tx = useTx();
  return (
    <label className="field">
      <span>
        {tx(label)}
        {required ? (
          <abbr
            aria-hidden="true"
            className="required-mark"
            title={tx("Required")}
          />
        ) : null}
      </span>
      {children}
      {error && <span className="text-sm text-red-700">{tx(error)}</span>}
    </label>
  );
}

export function TextInput({
  error,
  decimalPlaces,
  allowNegative,
  keepLeadingZeros,
  type,
  inputMode,
  step,
  ...props
}: InputHTMLAttributes<HTMLInputElement> & {
  error?: string;
  decimalPlaces?: number;
  allowNegative?: boolean;
  keepLeadingZeros?: boolean;
}) {
  if (type === "date") {
    return <DateInput error={error} {...props} />;
  }
  const mode = englishDigitsModeFromInput({
    type,
    inputMode,
    step,
    decimalPlaces,
    allowNegative,
    keepLeadingZeros,
  });
  const ariaInvalid = error ? true : props["aria-invalid"];
  if (!mode) {
    return (
      <input
        {...props}
        aria-invalid={ariaInvalid}
        className="input"
        inputMode={inputMode}
        step={step}
        type={type}
      />
    );
  }
  return (
    <DigitInput
      {...props}
      aria-invalid={ariaInvalid}
      className="input"
      mode={mode}
    />
  );
}

export function DateInput({
  error,
  value,
  defaultValue,
  onChange,
  className,
  ...props
}: InputHTMLAttributes<HTMLInputElement> & { error?: string | undefined }) {
  const [uncontrolled, setUncontrolled] = useState(
    typeof defaultValue === "string" ? defaultValue : "",
  );
  const iso = typeof value === "string" ? value : uncontrolled;
  const display = formatAppDate(iso);
  return (
    <span
      className={
        className
          ? `app-date ${display ? "" : "is-empty"} ${className}`
          : `app-date ${display ? "" : "is-empty"}`
      }
      data-date={display || "dd-mm-yyyy"}
    >
      <input
        {...props}
        aria-invalid={error ? true : props["aria-invalid"]}
        className="input app-date-native"
        onChange={(event) => {
          if (typeof value !== "string") setUncontrolled(event.target.value);
          onChange?.(event);
        }}
        type="date"
        {...(typeof value === "string" ? { value } : { defaultValue })}
      />
    </span>
  );
}

export function SelectInput(
  props: SelectHTMLAttributes<HTMLSelectElement> & { error?: string },
) {
  const { error, ...rest } = props;
  return (
    <select
      {...rest}
      aria-invalid={error ? true : undefined}
      className="input"
    />
  );
}

export function CommandForm({
  title,
  pending,
  error,
  confirmLabel,
  onSubmit,
  onCancel,
  children,
}: {
  title: string;
  pending: boolean;
  error: string;
  confirmLabel: string;
  onSubmit: (form: FormData) => void;
  onCancel: () => void;
  children?: ReactNode;
}) {
  const tx = useTx();
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    onSubmit(new FormData(event.currentTarget));
  }

  return (
    <FormDialog
      onClose={onCancel}
      onSubmit={submit}
      pending={pending}
      title={title}
    >
      <Alert message={error} />
      {children}
      <div>
        <button
          className="button button-cancel"
          disabled={pending}
          onClick={onCancel}
          type="button"
        >
          {" "}
          {tx("Back")}{" "}
        </button>
        <button
          className={actionButtonClass(confirmLabel)}
          disabled={pending}
          type="submit"
        >
          {tx(confirmLabel)}
        </button>
      </div>
    </FormDialog>
  );
}

export function ReasonField({
  label,
  name = "reason",
  error,
  required = true,
  defaultValue,
}: {
  label: string;
  name?: string;
  error?: string | undefined;
  required?: boolean;
  defaultValue?: string;
}) {
  return (
    <Field error={error} label={label} required={required}>
      <textarea
        className="input min-h-24"
        defaultValue={defaultValue}
        name={name}
        required={required}
      />
    </Field>
  );
}

export function ServerFacts({
  rows,
}: {
  rows: Array<{ label: string; value: string }>;
}) {
  const tx = useTx();
  return (
    <dl className="grid gap-2 sm:grid-cols-2">
      {rows.map((row) => (
        <div key={row.label}>
          <dt className="text-sm text-slate-500">{tx(row.label)}</dt>
          <dd className="font-medium">
            <IdentifierValue value={row.value} />
          </dd>
        </div>
      ))}
    </dl>
  );
}
