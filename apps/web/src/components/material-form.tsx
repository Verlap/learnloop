"use client";

import { useRouter } from "next/navigation";
import { useLocale, useTranslations } from "next-intl";
import { type DragEvent, type SubmitEvent, useEffect, useId, useRef, useState } from "react";

import { getPathname } from "@/i18n/navigation";
import { ApiError } from "@/lib/api/client";
import { type Material, useCreateMaterial } from "@/lib/materials/materials";

import { TextField } from "./text-field";

const MAX_FILE_BYTES = 4 * 1024 * 1024;
const EXTENSIONS = [".pdf", ".docx", ".txt"];

const BUTTON =
  "self-start rounded-md bg-foreground px-4 py-2 font-medium text-background disabled:opacity-60";
const ERROR = "text-sm text-red-700 dark:text-red-400";

export function MaterialForm() {
  const t = useTranslations("Materials");
  const [mode, setMode] = useState<"file" | "paste">("file");
  const privacyId = useId();

  const router = useRouter();
  const locale = useLocale();
  function open({ id }: Material) {
    router.push(getPathname({ href: { pathname: "/materials/[id]", params: { id } }, locale }));
  }

  return (
    <section aria-labelledby={`${privacyId}-title`} className="flex flex-col gap-4">
      <h2 id={`${privacyId}-title`} className="text-xl font-semibold">
        {t("addTitle")}
      </h2>
      <p className="rounded-md border border-amber-700 px-3 py-2 text-sm dark:border-amber-400">
        {t("privacy")}
      </p>
      <fieldset className="flex flex-wrap gap-x-6 gap-y-2">
        <legend className="mb-1 font-medium">{t("mode")}</legend>
        <label className="flex items-center gap-2">
          <input
            type="radio"
            name="mode"
            checked={mode === "file"}
            onChange={() => setMode("file")}
          />
          {t("modeFile")}
        </label>
        <label className="flex items-center gap-2">
          <input
            type="radio"
            name="mode"
            checked={mode === "paste"}
            onChange={() => setMode("paste")}
          />
          {t("modePaste")}
        </label>
      </fieldset>
      {mode === "file" ? <FileForm onCreated={open} /> : <PasteForm onCreated={open} />}
    </section>
  );
}

type FormProps = { onCreated: (material: Material) => void };

function FileForm({ onCreated }: FormProps) {
  const t = useTranslations("Materials");
  const inputRef = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File>();
  const [dragging, setDragging] = useState(false);
  // An object, so that failing twice in the same way moves the focus again.
  const [error, setError] = useState<{ message: string }>();
  const create = useCreateMaterial((material) => {
    setFile(undefined); // Next.js keeps this page, with its state, for when the person returns
    onCreated(material);
  });

  useEffect(() => {
    if (error) inputRef.current?.focus();
  }, [error]);

  function choose(chosen: File | undefined) {
    if (!chosen || create.isPending) return;
    setFile(chosen);
    setError(undefined);
  }

  function drop(event: DragEvent) {
    event.preventDefault();
    setDragging(false);
    choose(event.dataTransfer.files[0]);
  }

  function problem(): string | undefined {
    if (!file) return t("errors.fileRequired");
    const name = file.name.toLowerCase();
    if (!EXTENSIONS.some((extension) => name.endsWith(extension))) return t("errors.fileType");
    if (file.size > MAX_FILE_BYTES) return t("errors.fileTooLarge");
  }

  function submit(event: SubmitEvent) {
    event.preventDefault();
    if (create.isPending) return;
    const message = problem();
    setError(message ? { message } : undefined);
    if (message || !file) return;
    create.mutate(file, { onError: (failure) => setError({ message: t(errorKey(failure)) }) });
  }

  return (
    <form noValidate onSubmit={submit} className="flex flex-col gap-4">
      {/* Dropping is an extra for the mouse: the input inside does the same with the keyboard. */}
      <div
        role="presentation"
        onDragOver={(event) => {
          event.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={drop}
        className={`flex flex-col gap-2 rounded-md border-2 border-dashed px-4 py-6 ${
          dragging ? "border-foreground" : "border-neutral-500"
        }`}
      >
        <label htmlFor="file" className="font-medium">
          {t("file")}
        </label>
        <input
          ref={inputRef}
          id="file"
          type="file"
          accept={EXTENSIONS.join(",")}
          aria-invalid={error ? true : undefined}
          aria-describedby={error ? "file-error file-hint" : "file-hint"}
          onChange={(event) => {
            choose(event.target.files?.[0]);
            event.target.value = ""; // so that choosing the same file again is noticed
          }}
          className="text-transparent file:mr-3 file:rounded-md file:border file:border-solid file:border-neutral-500 file:px-3 file:py-1 file:text-foreground"
        />
        <p id="file-hint" className="text-sm text-neutral-600 dark:text-neutral-400">
          {t("fileHint")}
        </p>
        <p role="status" className="break-all">
          {file && t("fileSelected", { name: file.name })}
        </p>
        {error && (
          <p id="file-error" className={ERROR}>
            {error.message}
          </p>
        )}
      </div>
      <button type="submit" disabled={create.isPending} className={BUTTON}>
        {create.isPending ? t("uploading") : t("upload")}
      </button>
    </form>
  );
}

function PasteForm({ onCreated }: FormProps) {
  const t = useTranslations("Materials");
  const formRef = useRef<HTMLFormElement>(null);
  const [errors, setErrors] = useState<{ title?: string; text?: string }>({});
  const create = useCreateMaterial((material) => {
    formRef.current?.reset(); // Next.js keeps this page for when the person returns
    onCreated(material);
  });

  useEffect(() => {
    formRef.current?.querySelector<HTMLElement>("[aria-invalid=true]")?.focus();
  }, [errors]);

  function submit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    if (create.isPending) return;
    const values = new FormData(event.currentTarget);
    const title = String(values.get("title")).trim();
    const text = String(values.get("text"));

    const found: typeof errors = {};
    if (!title) found.title = t("errors.titleRequired");
    else if ([...title].length > 200) found.title = t("errors.titleTooLong");
    if (!text.trim()) found.text = t("errors.textRequired");
    setErrors(found);
    if (found.title || found.text) return;

    create.mutate(
      { title, text },
      {
        onError: (failure) => {
          const key = errorKey(failure);
          setErrors({ text: t(key === "errors.fileTooLarge" ? "errors.textTooLarge" : key) });
        },
      },
    );
  }

  return (
    <form ref={formRef} noValidate onSubmit={submit} className="flex flex-col gap-4">
      <TextField name="title" label={t("titleField")} autoComplete="off" error={errors.title} />
      <div className="flex flex-col gap-1">
        <label htmlFor="text" className="font-medium">
          {t("text")}
        </label>
        <textarea
          id="text"
          name="text"
          rows={10}
          aria-invalid={errors.text ? true : undefined}
          aria-describedby={errors.text ? "text-error" : undefined}
          className="rounded-md border border-neutral-500 bg-transparent px-3 py-2 aria-invalid:border-red-700 dark:aria-invalid:border-red-400"
        />
        {errors.text && (
          <p id="text-error" className={ERROR}>
            {errors.text}
          </p>
        )}
      </div>
      <button type="submit" disabled={create.isPending} className={BUTTON}>
        {create.isPending ? t("saving") : t("save")}
      </button>
    </form>
  );
}

function errorKey(error: Error) {
  switch (error instanceof ApiError ? error.code : undefined) {
    case "INVALID_FILE":
      return "errors.invalidFile";
    case "FILE_TOO_LARGE":
      return "errors.fileTooLarge";
    case "NO_TEXT":
      return "errors.noText";
    default:
      return "errors.unexpected";
  }
}
