"use client";

import { useFormatter, useTranslations } from "next-intl";
import { useState } from "react";

import { ApiError } from "@/lib/api/client";
import {
  type GenerationDetail,
  type Style,
  STYLES,
  type SummaryBlock,
  useGeneration,
  useRequestSummary,
} from "@/lib/generations/generations";
import type { MaterialWithSections } from "@/lib/materials/materials";

import { AiContent } from "./ai-content";
import { GeneratedMarkdown } from "./generated-markdown";
import { Sources } from "./sources";

type Sections = MaterialWithSections["sections"];

export function SummaryPanel({ material }: { material: MaterialWithSections }) {
  const t = useTranslations("Study");
  const latest = material.generations.find((generation) => generation.kind === "summary");
  const [chosen, setChosen] = useState<Style>();
  const style = chosen ?? latest?.options.style ?? "brief";
  // Asked for in this visit; the others come with the material.
  const [requested, setRequested] = useState<Partial<Record<Style, string>>>({});

  const request = useRequestSummary(material.id, (generation) =>
    setRequested((previous) => ({ ...previous, [style]: generation.id })),
  );
  const id =
    requested[style] ??
    material.generations.find(({ kind, options }) => kind === "summary" && options.style === style)
      ?.id;
  const { data: generation, isError, refetch } = useGeneration(id);

  function choose(next: Style) {
    setChosen(next);
    request.reset();
  }

  function button(label: string, regenerate: boolean) {
    return (
      <button
        type="button"
        disabled={request.isPending}
        onClick={() => request.mutate({ style, regenerate })}
        className="self-start rounded-md bg-foreground px-4 py-2 font-medium text-background disabled:opacity-60"
      >
        {label}
      </button>
    );
  }

  function result() {
    if (id === undefined) return button(t("generate"), false);
    if (!generation) {
      return isError ? (
        <div role="alert" className="flex flex-col items-start gap-2">
          <p>{t("loadError")}</p>
          <button type="button" onClick={() => refetch()} className="underline">
            {t("retry")}
          </button>
        </div>
      ) : (
        <p role="status">{t("loading")}</p>
      );
    }
    if (generation.status === "pending") return <p role="status">{t("generating")}</p>;
    if (generation.status === "failed") {
      return (
        <>
          <p role="alert">{t("failed")}</p>
          {button(t("retry"), false)}
        </>
      );
    }
    return (
      <>
        <SummaryContent content={generation.content} sections={material.sections} />
        {button(t("regenerate"), true)}
      </>
    );
  }

  return (
    <section aria-labelledby="summary" className="flex flex-col gap-4">
      <h2 id="summary" className="text-xl font-semibold">
        {t("summary")}
      </h2>
      <fieldset disabled={request.isPending} className="flex flex-col gap-1">
        <legend className="mb-1 font-medium">{t("style")}</legend>
        {STYLES.map((option) => (
          <label key={option} className="flex items-center gap-2">
            <input
              type="radio"
              name="style"
              checked={option === style}
              onChange={() => choose(option)}
            />
            {t(`styles.${option}`)}
          </label>
        ))}
      </fieldset>
      {request.isError && <RequestError error={request.error} />}
      {result()}
    </section>
  );
}

function RequestError({ error }: { error: Error }) {
  const t = useTranslations("Study");
  const code = error instanceof ApiError ? error.code : undefined;
  const seconds =
    error instanceof ApiError && code === "RATE_LIMITED" ? error.retryAfter : undefined;

  function message() {
    if (code === "DEMO_LIMIT_REACHED") return t("limitDemo");
    if (seconds === undefined) return t("unexpected");
    const minutes = Math.ceil(seconds / 60);
    return minutes < 60
      ? t("limitMinutes", { minutes })
      : t("limitHours", { hours: Math.ceil(minutes / 60) });
  }

  return <p role="alert">{message()}</p>;
}

type ContentProps = { content: GenerationDetail["content"]; sections: Sections };

function SummaryContent({ content, sections }: ContentProps) {
  const t = useTranslations("Study");
  const format = useFormatter();
  if (!content) return null;

  const terms = content.blocks.filter((block) => block.kind === "term");
  const topics = [
    ...new Set(content.blocks.filter(({ kind }) => kind === "topic").map((b) => b.topic_id)),
  ];
  // An example goes with its topic, if the summary has it.
  const inTopic = (block: SummaryBlock) =>
    ["topic", "example", "ai_example"].includes(block.kind) && topics.includes(block.topic_id);
  const others = content.blocks.filter((block) => block.kind !== "term" && !inTopic(block));
  const kinds = [...new Set(others.map((block) => block.kind))];

  return (
    <div className="flex flex-col gap-5">
      <p className="text-sm text-neutral-600 dark:text-neutral-400">{t("disclaimer")}</p>
      {content.missing_topics.length > 0 && (
        <p className="rounded-md border border-amber-700 px-3 py-2 text-sm dark:border-amber-400">
          {t("missingTopics", { topics: format.list(content.missing_topics) })}
        </p>
      )}
      {content.missing_points.length > 0 && (
        <div className="rounded-md border border-amber-700 px-3 py-2 text-sm dark:border-amber-400">
          <p>{t("missingPoints")}</p>
          <ul className="list-disc pl-5">
            {content.missing_points.map(({ topic, points }, index) => (
              <li key={index}>
                <span className="font-medium">{topic}</span>: {format.list(points)}
              </li>
            ))}
          </ul>
        </div>
      )}
      {topics.length > 0 && (
        <div className="flex flex-col gap-3">
          <h3 className="text-lg font-semibold">{t("kinds.topic")}</h3>
          <ul className="flex flex-col gap-4">
            {topics.map((id) => (
              <TopicParts
                key={id}
                blocks={content.blocks.filter((block) => inTopic(block) && block.topic_id === id)}
                sections={sections}
                terms={terms}
              />
            ))}
          </ul>
        </div>
      )}
      {kinds.map((kind) => (
        <div key={kind} className="flex flex-col gap-3">
          <h3 className="text-lg font-semibold">{t(`kinds.${kind}`)}</h3>
          <ul className="flex flex-col gap-4">
            {others
              .filter((block) => block.kind === kind)
              .map((block, index) => (
                <li key={index} className="flex flex-col gap-1">
                  {block.heading && <h4 className="font-semibold">{block.heading}</h4>}
                  <Block block={block} sections={sections} terms={terms} />
                </li>
              ))}
          </ul>
        </div>
      ))}
      {terms.length > 0 && <Dictionary terms={terms} sections={sections} />}
    </div>
  );
}

type PartsProps = { blocks: SummaryBlock[]; sections: Sections; terms: SummaryBlock[] };

/** All that the summary says about a topic, under a single title. */
function TopicParts({ blocks, sections, terms }: PartsProps) {
  const t = useTranslations("Study");
  const parts = blocks.filter(({ kind }) => kind === "topic");
  const examples = blocks.filter(({ kind }) => kind !== "topic");

  return (
    <li className="flex flex-col gap-3">
      <h4 className="font-semibold">{parts[0].heading}</h4>
      {parts.map((block, index) => (
        <div key={index} className="flex flex-col gap-1">
          <Block block={block} sections={sections} terms={terms} />
        </div>
      ))}
      {examples.map((block, index) => (
        <div key={index} className="flex flex-col gap-1">
          {block.kind === "example" && <p className="font-medium">{t("kinds.example")}</p>}
          <Block block={block} sections={sections} terms={terms} />
        </div>
      ))}
    </li>
  );
}

type BlockProps = { block: SummaryBlock; sections: Sections; terms: SummaryBlock[] };

function Block({ block, sections, terms }: BlockProps) {
  const t = useTranslations("Study");

  if (block.kind === "ai_example") {
    return (
      <AiContent label={t("aiLabel")} notice={t("aiNotice")}>
        <GeneratedMarkdown terms={terms}>{block.body_md}</GeneratedMarkdown>
      </AiContent>
    );
  }

  return (
    <>
      <GeneratedMarkdown terms={terms}>{block.body_md}</GeneratedMarkdown>
      <Sources citations={block.citations} sections={sections} />
    </>
  );
}

/** Every difficult word, with the explanations that are not in the material apart. */
function Dictionary({ terms, sections }: { terms: SummaryBlock[]; sections: Sections }) {
  const t = useTranslations("Study");
  const fromMaterial = terms.filter(({ citations }) => citations.length > 0);
  const byAi = terms.filter(({ citations }) => citations.length === 0);

  function list(words: SummaryBlock[]) {
    return (
      <dl className="flex flex-col gap-3">
        {words.map((term) => (
          <div key={term.heading}>
            <dt className="font-semibold">{term.heading}</dt>
            <dd className="flex flex-col gap-1">
              <GeneratedMarkdown>{term.body_md}</GeneratedMarkdown>
              {term.citations.length > 0 && (
                <Sources citations={term.citations} sections={sections} />
              )}
            </dd>
          </div>
        ))}
      </dl>
    );
  }

  return (
    <div className="flex flex-col gap-3">
      <h3 className="text-lg font-semibold">{t("dictionary")}</h3>
      {fromMaterial.length > 0 && list(fromMaterial)}
      {byAi.length > 0 && (
        <AiContent label={t("aiTermLabel")} notice={t("aiTermNotice")}>
          {list(byAi)}
        </AiContent>
      )}
    </div>
  );
}
