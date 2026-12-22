"use client";

import { useTranslations } from "next-intl";
import { type ReactNode, type SubmitEvent, useEffect, useRef } from "react";

export type FieldErrors = Record<string, string | undefined>;

type Props = {
  submitLabel: string;
  pending: boolean;
  /** Error messages by field name. The first field with one gets the focus. */
  fieldErrors: FieldErrors;
  formError?: string;
  onSubmit: (values: Record<string, string>) => void;
  children: ReactNode;
};

export function AuthForm({
  submitLabel,
  pending,
  fieldErrors,
  formError,
  onSubmit,
  children,
}: Props) {
  const t = useTranslations("Auth");
  const formRef = useRef<HTMLFormElement>(null);

  // After rendering, so that screen readers find the error already tied to the field.
  useEffect(() => {
    formRef.current?.querySelector<HTMLInputElement>("[aria-invalid=true]")?.focus();
  }, [fieldErrors]);

  // Next.js keeps the page hidden after leaving it; the password must not stay there.
  useEffect(() => {
    const form = formRef.current;
    return () => form?.reset();
  }, []);

  function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    if (pending) return;
    const values = new FormData(event.currentTarget);
    onSubmit(Object.fromEntries([...values].map(([name, value]) => [name, String(value)])));
  }

  return (
    // method="post" keeps the password out of the URL if it is sent before hydration.
    <form ref={formRef} method="post" noValidate onSubmit={handleSubmit} className="flex flex-col gap-5">
      {children}
      {formError && (
        <p role="alert" className="text-red-700 dark:text-red-400">
          {formError}
        </p>
      )}
      <button
        type="submit"
        disabled={pending}
        className="rounded-md bg-foreground px-4 py-2 font-medium text-background disabled:opacity-60"
      >
        {pending ? t("submitting") : submitLabel}
      </button>
    </form>
  );
}
