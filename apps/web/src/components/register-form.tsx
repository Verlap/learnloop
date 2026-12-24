"use client";

import { useMutation } from "@tanstack/react-query";
import { useTranslations } from "next-intl";
import { useState } from "react";

import { Link } from "@/i18n/navigation";
import { api, ApiError } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";
import { EMAIL_PATTERN } from "@/lib/auth/email";
import type { User } from "@/lib/auth/session";
import { useEnter } from "@/lib/auth/use-enter";

import { AuthForm, type FieldErrors } from "./auth-form";
import { LINK } from "./styles";
import { TextField } from "./text-field";

type RegisterRequest = components["schemas"]["RegisterRequest"];

// Counted as the API does: by characters, not by UTF-16 units.
const length = (text: string) => [...text].length;

export function RegisterForm() {
  const t = useTranslations("Auth");
  const { query, enter } = useEnter();
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({});
  const [formError, setFormError] = useState<string>();

  const register = useMutation({
    mutationFn: (body: RegisterRequest) => api.post<User>("/auth/register", body),
    onSuccess: enter,
    onError: (error) => {
      const code = error instanceof ApiError ? error.code : undefined;
      if (code === "EMAIL_TAKEN") setFieldErrors({ email: t("errors.emailTaken") });
      // The other rules are checked below, so only the API's stricter email check can fail.
      else if (code === "INVALID_INPUT") setFieldErrors({ email: t("errors.emailInvalid") });
      else setFormError(t("errors.unexpected"));
    },
  });

  function submit(values: Record<string, string>) {
    const name = values.name.trim();
    const email = values.email.trim();
    const { password } = values;

    const errors: FieldErrors = {};
    if (!name) errors.name = t("errors.nameRequired");
    else if (length(name) > 100) errors.name = t("errors.nameTooLong");
    if (!EMAIL_PATTERN.test(email)) errors.email = t("errors.emailInvalid");
    if (length(password) < 10) errors.password = t("errors.passwordTooShort");
    else if (length(password) > 128) errors.password = t("errors.passwordTooLong");

    setFieldErrors(errors);
    setFormError(undefined);
    if (Object.keys(errors).length === 0) register.mutate({ name, email, password });
  }

  return (
    <>
      <AuthForm
        submitLabel={t("registerSubmit")}
        pending={register.isPending}
        fieldErrors={fieldErrors}
        formError={formError}
        onSubmit={submit}
      >
        <TextField name="name" label={t("name")} autoComplete="name" error={fieldErrors.name} />
        <TextField
          name="email"
          type="email"
          label={t("email")}
          autoComplete="email"
          error={fieldErrors.email}
        />
        <TextField
          name="password"
          type="password"
          label={t("password")}
          hint={t("passwordHint")}
          autoComplete="new-password"
          error={fieldErrors.password}
        />
      </AuthForm>
      <p>
        {t("haveAccount")}{" "}
        <Link href={{ pathname: "/login", query }} className={LINK}>
          {t("loginSubmit")}
        </Link>
      </p>
    </>
  );
}
