import { useCallback, useEffect, useState } from "react";
import { FileText, ShieldCheck, Trash2, UploadCloud } from "lucide-react";
import api from "../api/client";
import Layout from "../components/Layout";
import LoadingSpinner from "../components/LoadingSpinner";
import { useToast } from "../context/ToastContext";
import { formatBytes, formatDate, getErrorMessage } from "../utils/format";

export default function DocumentsPage() {
  const toast = useToast();
  const [docs, setDocs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);

  const loadDocs = useCallback(async () => {
    try {
      const res = await api.get("/documents");
      setDocs(res.data);
    } catch (err) {
      toast.error(getErrorMessage(err, "Failed to load documents"));
    } finally {
      setLoading(false);
    }
  }, [toast]);

  useEffect(() => {
    loadDocs();
  }, [loadDocs]);

  const handleUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    if (!file.name.toLowerCase().endsWith(".pdf")) {
      toast.error("Only PDF files are supported");
      return;
    }

    const formData = new FormData();
    formData.append("file", file);
    setUploading(true);
    try {
      await api.post("/documents/upload", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      toast.success(`Indexed "${file.name}" into your private ChromaDB knowledge base`);
      loadDocs();
    } catch (err) {
      toast.error(getErrorMessage(err, "Failed to upload PDF"));
    } finally {
      setUploading(false);
      e.target.value = "";
    }
  };

  const handleDelete = async (id) => {
    try {
      await api.delete(`/documents/${id}`);
      toast.success("Document and vector chunks deleted");
      loadDocs();
    } catch (err) {
      toast.error(getErrorMessage(err, "Failed to delete document"));
    }
  };

  return (
    <Layout
      title="Document Management (RAG)"
      subtitle="Upload financial PDFs (bank statements, policies, tax guides) for private AI retrieval"
    >
      <div className="space-y-6">
        <label className="block rounded-2xl border-2 border-dashed border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 p-8 text-center cursor-pointer hover:border-indigo-500 transition">
          <input type="file" accept=".pdf,application/pdf" onChange={handleUpload} className="hidden" disabled={uploading} />
          <UploadCloud className="w-10 h-10 text-indigo-500 mx-auto mb-3" />
          <p className="text-sm font-semibold">
            {uploading ? "Extracting text with PyMuPDF and indexing embeddings..." : "Click to upload a financial PDF document"}
          </p>
          <p className="text-xs text-slate-400 mt-1 flex items-center justify-center gap-1">
            <ShieldCheck className="w-3.5 h-3.5 text-emerald-500" />
            Max 10 MB • Strictly isolated to your user account in ChromaDB
          </p>
        </label>

        {loading ? (
          <LoadingSpinner label="Loading uploaded documents..." />
        ) : docs.length === 0 ? (
          <div className="rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-10 text-center text-sm text-slate-500">
            No PDFs uploaded yet. Upload a document above and ask the AI Assistant about it!
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {docs.map((doc) => (
              <div
                key={doc.id}
                className="rounded-2xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-5 flex flex-col justify-between"
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="flex items-start gap-3 min-w-0">
                    <div className="p-2.5 rounded-xl bg-indigo-500/10 text-indigo-500 shrink-0">
                      <FileText className="w-5 h-5" />
                    </div>
                    <div className="min-w-0">
                      <h3 className="text-sm font-semibold truncate">{doc.original_filename}</h3>
                      <p className="text-xs text-slate-400 mt-0.5">
                        {formatBytes(doc.file_size)} • {doc.page_count} page(s) • {doc.chunk_count} chunks
                      </p>
                    </div>
                  </div>
                  <button
                    onClick={() => handleDelete(doc.id)}
                    className="p-1.5 rounded-lg text-slate-400 hover:text-rose-500 hover:bg-rose-500/10"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>

                <div className="mt-4 pt-3 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between text-xs">
                  <span className="px-2 py-0.5 rounded-full bg-emerald-500/15 text-emerald-500 font-medium capitalize">
                    {doc.status}
                  </span>
                  <span className="text-slate-400">{formatDate(doc.created_at)}</span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </Layout>
  );
}
