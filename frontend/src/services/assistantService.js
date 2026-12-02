// Assistant Service API calls (backend: /api/assistant) — the "Policy Help" chatbot and its knowledge base
import api from "./api";

// Client: ask Policy Help about my own active policies (takes 5–20 seconds).
// history = earlier messages [{ role: "user" | "assistant", content }] so follow-up questions make sense.
export const checkCoverage = (situation, history = []) =>
  api.post("/assistant/coverage-check", { situation, history }).then((r) => r.data);

// True when the backend says the assistant is offline (Ollama / Azure / pgvector not available)
export const isAssistantOffline = (error) => error?.response?.status === 503;

// Admin: knowledge documents
export const getKnowledgeDocuments = () => api.get("/assistant/documents").then((r) => r.data);

export const uploadKnowledgeDocument = ({ file, title, planId, docType, version }) => {
  const form = new FormData();
  form.append("file", file);
  form.append("title", title);
  form.append("doc_type", docType);
  form.append("version", version);
  if (planId) form.append("plan_id", planId); // left out = "All plans"
  return api.post("/assistant/documents", form).then((r) => r.data);
};

export const deleteKnowledgeDocument = (id) => api.delete(`/assistant/documents/${id}`);
export const reindexKnowledge = () => api.post("/assistant/reindex").then((r) => r.data);
