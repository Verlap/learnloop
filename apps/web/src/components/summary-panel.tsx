"use client";

import { useFormatter, useTranslations } from "next-intl";
import { useEffect, useRef, useState } from "react";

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
import { ReadingSheet } from "./reading-sheet";
import { Sources } from "./sources";
import { BUTTON, NOTE, RADIO, SOFT_BUTTON } from "./styles";

type Sections = MaterialWithSections["sections"];

/** The summaries of a study, one after another, and the ones that can still be added. */
export function SummaryPanel({ material }: { material: MaterialWithSections }) {
  const t = useTranslations("Study");
  // Asked for in this visit; the others come with the material.
  const [requested, setRequested] = useState<Partial<Record<Style, string>>>({});
  const request = useRequestSummary(material.id, ({ id, options }) =>
    setRequested((previous) => ({ ...previous, [options.style]: id })),
  );

  // The oldest first. A new version takes the place of the one before.
  const ids = new Map<Style, string>();
  for (const { kind, options, id } of material.generations.toReversed()) {
    if (kind === "summary") ids.set(options.style, id);
  }
  for (const [style, id] of Object.entries(requested)) ids.set(style as Style, id);

  const ask = (style: Style, regenerate = false) => request.mutate({ style, regenerate });
  const missing = STYLES.filter((style) => !ids.has(style));
  const error = request.isError && <RequestError error={request.error} />;

  if (ids.size === 0) {
    return (
      <>
        <FirstSummary pending={request.isPending} onAsk={ask} />
        {error}
      </>
    );
  }

  return (
    <>
      {[...ids].map(([style, id]) => (
        <Summary
          key={style}
          id={id}
          style={style}
          sections={material.sections}
          isNew={style in requested}
          pending={request.isPending}
          onAsk={(regenerate) => ask(style, regenerate)}
        />
      ))}
      {error}
      {missing.length > 0 && (
        <section
          aria-labelledby="add-summary"
          className="flex flex-col gap-3 border-t border-divider pt-5"
        >
          <h2 id="add-summary" className="font-sans text-base">
            {t("addTitle")}
          </h2>
          <div className="flex flex-wrap gap-2">
            {missing.map((style) => (
              <button
                key={style}
                type="button"
                disabled={request.isPending}
                onClick={() => ask(style)}
                className={SOFT_BUTTON}
              >
                {t(`names.${style}`)}
              </button>
            ))}
          </div>
        </section>
      )}
    </>
  );
}

type FirstProps = { pending: boolean; onAsk: (style: Style) => void };

/** The second step of a new study. */
function FirstSummary({ pending, onAsk }: FirstProps) {
  const t = useTranslations("Study");
  const [style, setStyle] = useState<Style>("brief");

  return (
    <div className="flex flex-col gap-5">
      <p className="text-sm font-semibold text-muted">{t("step")}</p>
      <fieldset disabled={pending} className="flex flex-col gap-2.5">
        <legend className="mb-3 font-serif text-2xl font-semibold">{t("style")}</legend>
        {STYLES.map((option) => (
          <label
            key={option}
            className="flex min-h-14 cursor-pointer items-center gap-4 rounded-2xl bg-card px-4 py-3 ring-1 ring-line has-checked:ring-2 has-checked:ring-accent"
          >
            <input
              type="radio"
              name="style"
              checked={option === style}
              onChange={() => setStyle(option)}
              className={RADIO}
            />
            {t(`styles.${option}`)}
          </label>
        ))}
      </fieldset>
      <button
        type="button"
        disabled={pending}
        onClick={() => onAsk(style)}
        className={`self-start ${BUTTON}`}
      >
        {t("generate")}
      </button>
    </div>
  );
}

type SummaryProps = {
  id: string;
  style: Style;
  sections: Sections;
  /** Asked for in this visit, so the page goes to it. */
  isNew: boolean;
  pending: boolean;
  onAsk: (regenerate: boolean) => void;
};

function Summary({ id, style, sections, isNew, pending, onAsk }: SummaryProps) {
  const t = useTranslations("Study");
  const { data: generation, isError, refetch } = useGeneration(id);
  const ref = useRef<HTMLElement>(null);

  useEffect(() => {
    if (isNew) ref.current?.scrollIntoView?.({ block: "start" });
  }, [isNew, id]);

  function button(label: string, onClick: () => void) {
    return (
      <button
        type="button"
        disabled={pending}
        onClick={onClick}
        className={`self-start ${SOFT_BUTTON}`}
      >
        {label}
      </button>
    );
  }

  function result() {
    if (!generation) {
      return isError ? (
        <div role="alert" className="flex flex-col items-start gap-3">
          <p>{t("loadError")}</p>
          {button(t("retry"), () => refetch())}
        </div>
      ) : (
        <p role="status">{t("loading")}</p>
      );
    }
    if (generation.status === "pending") {
      return (
        <div className="flex flex-wrap items-center gap-5">
          <ReadingSheet />
          <p role="status" className="min-w-48 flex-1 text-lg">
            {t("generating")}
          </p>
        </div>
      );
    }
    if (generation.status === "failed") {
      return (
        <>
          <p role="alert">{t("failed")}</p>
          {button(t("retry"), () => onAsk(false))}
        </>
      );
    }
    return (
      <>
        <SummaryContent content={generation.content} sections={sections} />
        {button(t("regenerate"), () => onAsk(true))}
      </>
    );
  }

  return (
    <article
      ref={ref}
      aria-labelledby={`summary-${style}`}
      className="flex scroll-mt-4 animate-appear flex-col gap-5 rounded-2xl bg-card p-4 sm:p-6"
    >
      <h2 id={`summary-${style}`} className="text-2xl">
        {t(`titles.${style}`)}
      </h2>
      {result()}
    </article>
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

  return <p role="alert" className={NOTE}>{message()}</p>;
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
      {content.missing_topics.length > 0 && (
        <p className={NOTE}>
          {t("missingTopics", { topics: format.list(content.missing_topics) })}
        </p>
      )}
      {content.missing_points.length > 0 && (
        <div className={NOTE}>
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
          <h3 className="text-xl">{t("kinds.topic")}</h3>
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
          <h3 className="text-xl">{t(`kinds.${kind}`)}</h3>
          <ul className="flex flex-col gap-4">
            {others
              .filter((block) => block.kind === kind)
              .map((block, index) => (
                <li key={index} className="flex flex-col gap-1">
                  {block.heading && <h4 className="text-lg">{block.heading}</h4>}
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
      <h4 className="text-lg">{parts[0].heading}</h4>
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

/**
 * Every difficult word. The explanations use words and comparisons of the AI, so all of them are
 * announced as generated, also the ones that have a quote.
 */
function Dictionary({ terms, sections }: { terms: SummaryBlock[]; sections: Sections }) {
  const t = useTranslations("Study");

  return (
    <div className="flex flex-col gap-3">
      <h3 className="text-xl">{t("dictionary")}</h3>
      <AiContent label={t("aiTermLabel")} notice={t("aiTermNotice")}>
        <dl className="flex flex-col gap-3">
          {terms.map((term) => (
            <div key={term.heading}>
              <dt className="font-semibold">{term.heading}</dt>
              <dd className="flex flex-col gap-1">
                <GeneratedMarkdown>{term.body_md}</GeneratedMarkdown>
                {term.citations.length > 0 && (
                  <Sources
                    citations={term.citations}
                    sections={sections}
                    label={t("inMaterial")}
                  />
                )}
              </dd>
            </div>
          ))}
        </dl>
      </AiContent>
    </div>
  );
}
