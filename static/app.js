const form = document.querySelector("#ask-form");
const submit = document.querySelector("#submit");
const status = document.querySelector("#status");
const answer = document.querySelector("#answer");
const errorOutput = document.querySelector("#error-output");
const question = document.querySelector("#question");
const documents = document.querySelector("#documents");
const emptyState = document.querySelector("#empty-state");
const questionCount = document.querySelector("#question-count");
const clearDocuments = document.querySelector("#clear-documents");

function newIdempotencyKey() {
  return (crypto.randomUUID ? crypto.randomUUID() : `${Date.now()}-${Math.random()}`);
}

function setStatus(text, type = "ready") {
  status.className = `status-chip ${type === "ready" ? "" : type}`;
  status.replaceChildren();
  const dot = document.createElement("span");
  status.append(dot, document.createTextNode(text));
}

function showError(error, requestId) {
  errorOutput.hidden = false;
  const next = error.next_step ? ` Наступний крок: ${error.next_step}` : "";
  errorOutput.textContent = `${error.message}${next}${requestId ? ` Request ID: ${requestId}` : ""}`;
}

function renderAnswer(payload) {
  answer.replaceChildren();
  emptyState.hidden = true;
  emptyState.style.display = "none";
  answer.hidden = false;
  answer.classList.add("visible");
  errorOutput.hidden = true;

  const meta = document.createElement("div");
  meta.className = "answer-meta";
  const providerName = payload.provider_kind === "mock" ? "Мок-провайдер" : payload.provider_kind;
  const provenanceName = payload.answer.provenance === "cache" ? "Кеш" :
    payload.answer.provenance === "mock" ? "мок-провайдер" :
    payload.answer.provenance === "main" ? "основна модель" :
    payload.answer.provenance === "fallback" ? "резервний провайдер" :
    payload.answer.provenance === "recorded" ? "записаний провайдер" : payload.answer.provenance;
  ["Провайдер: " + providerName,
   "Походження: " + provenanceName,
   payload.cache_hit ? "з кешу" : "нова відповідь"].forEach((text) => {
    const tag = document.createElement("span");
    tag.className = "answer-tag";
    tag.textContent = text;
    meta.append(tag);
  });
  answer.append(meta);

  const summary = document.createElement("h3");
  summary.className = "answer-summary";
  summary.textContent = payload.answer.summary;
  answer.append(summary);

  if (payload.answer.claims.length) {
    const explanation = document.createElement("div");
    explanation.className = "answer-explanation";
    const heading = document.createElement("strong");
    heading.textContent = "Як опрацьовано текст";
    const details = document.createElement("p");
    details.textContent =
      `Виділено ${payload.answer.claims.length} ${payload.answer.claims.length === 1 ? "релевантний пункт" : "релевантних пункти"}. ` +
      "Кожен пункт збережено окремо та зв'язано з фрагментом конспекту. " +
      "Кнопка перевірки дозволяє порівняти його з оригіналом.";
    explanation.append(heading, details);
    answer.append(explanation);
  }

  if (payload.answer.insufficient_data) {
    const insufficient = document.createElement("div");
    insufficient.className = "insufficient-banner";
    insufficient.textContent = "Даних недостатньо для підтвердження відповіді";
    answer.append(insufficient);
  }

  payload.answer.claims.forEach((claim) => {
    const block = document.createElement("div");
    block.className = "claim-card";
    const label = document.createElement("div");
    label.className = claim.verified ? "claim-label" : "claim-label unverified";
    label.textContent = claim.verified ? "Перевірено за джерелом" : "Не підтверджено";
    block.append(label);
    const text = document.createElement("p");
    text.textContent = claim.text;
    block.append(text);
    claim.sources.forEach((source) => {
      const sourceText = document.createElement("div");
      sourceText.className = "source-box";
      const title = document.createElement("strong");
      title.textContent = `${source.document}${source.section ? ` — ${source.section}` : ""}${source.page ? `, с. ${source.page}` : ""}`;
      sourceText.append(title);
      sourceText.append(document.createTextNode(`: ${source.excerpt}`));
      const verifyButton = document.createElement("button");
      verifyButton.type = "button";
      verifyButton.className = "verify-source";
      verifyButton.textContent = "Перевірити джерело";

      const verification = document.createElement("div");
      verification.className = "source-verification";
      verification.hidden = true;

      const claimInSource = source.excerpt
        .toLocaleLowerCase("uk")
        .includes(claim.text.toLocaleLowerCase("uk"));
      const result = document.createElement("strong");
      result.textContent = claimInSource
        ? "Збіг знайдено в оригінальному фрагменті"
        : "Точний збіг не знайдено";
      const original = document.createElement("p");
      original.textContent = `Оригінал: ${source.excerpt}`;
      const compared = document.createElement("p");
      compared.textContent = `Твердження: ${claim.text}`;
      verification.append(result, original, compared);

      verifyButton.addEventListener("click", () => {
        verification.hidden = false;
        verification.classList.toggle("source-verified");
        verifyButton.textContent = "Перевірку виконано";
        verifyButton.disabled = true;
      });
      block.append(sourceText, verifyButton, verification);
    });
    answer.append(block);
  });
}

question.addEventListener("input", () => {
  questionCount.textContent = `${question.value.length} / 1000`;
});

clearDocuments.addEventListener("click", () => {
  documents.value = "[]";
  documents.focus();
});

document.querySelectorAll(".example-chip").forEach((chip) => {
  chip.addEventListener("click", () => {
    question.value = chip.dataset.example;
    question.dispatchEvent(new Event("input"));
    question.focus();
  });
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  errorOutput.hidden = true;
  answer.replaceChildren();
  answer.classList.remove("visible");
  answer.hidden = true;
  emptyState.hidden = false;
  emptyState.style.display = "";

  if (!question.value.trim() || question.value.length < 3) {
    showError({ message: "Введіть запитання завдовжки від 3 символів.", next_step: "Виправте поле запитання." });
    question.focus();
    return;
  }

  let parsedDocuments;
  try {
    parsedDocuments = JSON.parse(documents.value || "[]");
    if (!Array.isArray(parsedDocuments)) throw new Error("Документи мають бути масивом");
  } catch (error) {
    showError({ message: "Некоректний JSON документів.", next_step: "Виправте JSON-фрагменти." });
    documents.focus();
    return;
  }

  submit.disabled = true;
  setStatus("Надсилання запиту...", "loading");
  try {
    const response = await fetch("/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json", "Idempotency-Key": newIdempotencyKey() },
      body: JSON.stringify({
        question: question.value,
        documents: parsedDocuments,
        user_id: document.querySelector("#user-id").value || "anonymous"
      })
    });
    const payload = await response.json();
    if (!response.ok) {
      const error = payload.error || { message: "Невідома помилка", next_step: "Повторіть пізніше", retryable: false };
      showError(error, error.request_id);
      setStatus(error.retryable ? "Тимчасова помилка" : "Запит відхилено", "error");
      return;
    }
    setStatus("Відповідь отримано");
    renderAnswer(payload);
  } catch (error) {
    showError({ message: "Помилка мережі. Сервер не відповів.", next_step: "Перевірте з'єднання й повторіть." }, null);
    setStatus("Помилка мережі", "error");
  } finally {
    submit.disabled = false;
  }
});
