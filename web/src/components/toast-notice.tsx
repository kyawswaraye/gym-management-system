"use client";

import { useEffect } from "react";

export function ToastNotice({
  message,
  onClose,
}: {
  message: string;
  onClose: () => void;
}) {
  useEffect(() => {
    const timer = window.setTimeout(onClose, 4000);
    return () => window.clearTimeout(timer);
  }, [message, onClose]);
  if (!message) return null;
  return (
    <div
      className="pointer-events-none fixed inset-x-0 bottom-6 z-[90] flex justify-center px-4"
      role="status"
    >
      <p className="rounded-full bg-slate-900 px-4 py-2 text-sm font-semibold text-white shadow-lg">
        {message}
      </p>
    </div>
  );
}
