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

type LoginRequest = components["schemas"]["LoginRequest"];

export function LoginForm() {
  const t = useTranslations("Auth");
  const { query, enter } = useEnter();
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({});
  const [formError, setFormError] = useState<string>();

  const login = useMutation({
    mutationFn: (body: LoginRequest) => api.post<User>("/auth/login", body),
    onSuccess: enter,
    onError: (error) => {
      const apiError = error instanceof ApiError ? error : undefined;
      // INVALID_INPUT: longer than any account allows, so it cannot be right either.
      if (apiError?.code === "UNAUTHORIZED" || apiError?.code === "INVALID_INPUT") {
        setFieldErrors({ password: t("errors.badCredentials") });
      } else if (apiError?.code === "RATE_LIMITED") {
        setFormError(t("errors.rateLimited", { seconds: apiError.retryAfter ?? 60 }));
      } else {
        setFormError(t("errors.unexpected"));
      }
    },
  });

  function submit(values: Record<string, string>) {
    const email = values.email.trim();
    const { password } = values;

    const errors: FieldErrors = {};
    if (!EMAIL_PATTERN.test(email)) errors.email = t("errors.emailInvalid");
    if (!password) errors.password = t("errors.passwordRequired");

    setFieldErrors(errors);
    setFormError(undefined);
    if (Object.keys(errors).length === 0) login.mutate({ email, password });
  }

  return (
    <>
      <AuthForm
        submitLabel={t("loginSubmit")}
        pending={login.isPending}
        fieldErrors={fieldErrors}
        formError={formError}
        onSubmit={submit}
      >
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
          autoComplete="current-password"
          error={fieldErrors.password}
        />
      </AuthForm>
      <p>
        {t("noAccount")}{" "}
        <Link href={{ pathname: "/register", query }} className={LINK}>
          {t("registerSubmit")}
        </Link>
      </p>
    </>
  );
}
