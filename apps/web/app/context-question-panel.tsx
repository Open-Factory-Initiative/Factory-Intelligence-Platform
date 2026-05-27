"use client";

import Link from "next/link";
import { FormEvent, useId, useState } from "react";

import {
  type ContextQuestionResponse,
  formatApiError,
  workbenchApi,
} from "../lib/api-client";

const exampleQuestions = [
  "What is the most important finding right now?",
  "Why was the primary detection flagged?",
  "How many recommendations are pending review?",
];
const confidenceLabels: Record<ContextQuestionResponse["confidence"], string> = {
  partial: "partial",
  supported: "supported",
  unsupported: "unsupported",
};

export function ContextQuestionPanel() {
  const questionId = useId();
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState<ContextQuestionResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmedQuestion = question.trim();
    if (!trimmedQuestion || isSubmitting) {
      return;
    }
    setIsSubmitting(true);
    setError(null);
    try {
      setAnswer(await workbenchApi.askContextQuestion({ question: trimmedQuestion }));
    } catch (submitError) {
      setAnswer(null);
      setError(formatApiError(submitError));
    } finally {
      setIsSubmitting(false);
    }
  }

  const suggestions = answer?.suggested_questions.length
    ? answer.suggested_questions
    : exampleQuestions;

  return (
    <section
      aria-labelledby="context-question-heading"
      className="context-question-panel"
    >
      <h2 className="sr-only" id="context-question-heading">
        Ask about current factory context
      </h2>
      <form className="context-question-form" onSubmit={onSubmit}>
        <label className="sr-only" htmlFor={questionId}>
          Ask about current factory context
        </label>
        <div>
          <input
            id={questionId}
            onChange={(event) => setQuestion(event.target.value)}
            placeholder="Ask about detections, evidence, recommendations, source health, or current batch..."
            type="text"
            value={question}
          />
          <button disabled={isSubmitting || question.trim().length === 0} type="submit">
            {isSubmitting ? "Checking..." : "Ask"}
          </button>
        </div>
      </form>

      <div aria-live="polite" className="context-question-result">
        {error ? (
          <p role="status">Question failed: {error}</p>
        ) : null}
        {answer ? (
          <article>
            <div className="context-question-result-heading">
              <span className={`context-confidence context-confidence-${answer.confidence}`}>
                {confidenceLabels[answer.confidence]}
              </span>
              <strong>{answer.question}</strong>
            </div>
            <p>{answer.answer}</p>
            {answer.sources.length > 0 ? (
              <ul aria-label="Context answer sources" className="context-source-list">
                {answer.sources.map((source) => (
                  <li key={`${source.type}-${source.id}`}>
                    <Link href={source.href}>
                      {source.label}
                      <span>{source.type}</span>
                    </Link>
                  </li>
                ))}
              </ul>
            ) : null}
            {answer.confidence === "unsupported" ? (
              <div className="context-question-suggestions">
                <span className="status-label">Try asking</span>
                <ul>
                  {suggestions.map((suggestion) => (
                    <li key={suggestion}>{suggestion}</li>
                  ))}
                </ul>
              </div>
            ) : null}
          </article>
        ) : null}
      </div>
    </section>
  );
}
