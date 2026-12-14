import { useCallback, useEffect, useMemo, useState } from "react";
import { api } from "./api";
import { AuthScreen } from "./components/AuthScreen";
import { PromptBar } from "./components/PromptBar";
import { JobGallery } from "./components/JobGallery";
import { ImageModal } from "./components/ImageModal";

const TOKEN_KEY = "mom_studio_token";
const USER_KEY = "mom_studio_user";

export default function App() {
  const [token, setToken] = useState(() => localStorage.getItem(TOKEN_KEY) || "");
  const [user, setUser] = useState(() => {
    try {
      const saved = localStorage.getItem(USER_KEY);
      return saved ? JSON.parse(saved) : null;
    } catch {
      return null;
    }
  });
  const [jobs, setJobs] = useState([]);
  const [queueStatus, setQueueStatus] = useState(null);
  const [selectedJob, setSelectedJob] = useState(null);
  const [filter, setFilter] = useState("all");
  const [prompt, setPrompt] = useState("");
  const [style, setStyle] = useState("cinematic");
  const [mediaType, setMediaType] = useState("image");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  function handleAuthenticated(newToken, newUser) {
    localStorage.setItem(TOKEN_KEY, newToken);
    localStorage.setItem(USER_KEY, JSON.stringify(newUser));
    setToken(newToken);
    setUser(newUser);
  }

  function handleLogout() {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
    setToken("");
    setUser(null);
    setJobs([]);
  }

  const fetchData = useCallback(async () => {
    if (!token) return;
    try {
      const [jobsData, statusData] = await Promise.all([
        api.listJobs(token),
        api.queueStatus().catch(() => null),
      ]);
      setJobs(jobsData);
      if (statusData) setQueueStatus(statusData);
    } catch (err) {
      if (err.message.includes("401") || err.message.toLowerCase().includes("invalid token")) {
        handleLogout();
      }
    }
  }, [token]);

  useEffect(() => {
    if (!token) return;
    fetchData();
    const timer = setInterval(fetchData, 2000);
    return () => clearInterval(timer);
  }, [token, fetchData]);

  async function handleSubmitPrompt(payload) {
    setBusy(true);
    setError("");
    try {
      const created = await api.createJob(token, payload);
      setJobs((prev) => [created, ...prev]);
      fetchData();
      return true;
    } catch (err) {
      setError(err.message);
      return false;
    } finally {
      setBusy(false);
    }
  }

  async function handleSubmitBatch(items) {
    setBusy(true);
    setError("");
    try {
      for (const item of items) {
        await api.createJob(token, item);
      }
      await fetchData();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  function handleReusePrompt(nextPrompt, nextStyle, nextMediaType) {
    setPrompt(nextPrompt);
    if (nextStyle) setStyle(nextStyle);
    if (nextMediaType) setMediaType(nextMediaType);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  const counts = useMemo(() => {
    return {
      all: jobs.length,
      active: jobs.filter((j) => j.status === "QUEUED" || j.status === "PROCESSING").length,
      completed: jobs.filter((j) => j.status === "COMPLETED").length,
      w1: jobs.filter((j) => j.worker_id?.includes("1")).length,
      w2: jobs.filter((j) => j.worker_id?.includes("2")).length,
    };
  }, [jobs]);

  const filteredJobs = useMemo(() => {
    if (filter === "active") {
      return jobs.filter((j) => j.status === "QUEUED" || j.status === "PROCESSING");
    }
    if (filter === "completed") {
      return jobs.filter((j) => j.status === "COMPLETED");
    }
    if (filter === "worker-1") {
      return jobs.filter((j) => j.worker_id?.includes("1"));
    }
    if (filter === "worker-2") {
      return jobs.filter((j) => j.worker_id?.includes("2"));
    }
    return jobs;
  }, [jobs, filter]);

  if (!token || !user) {
    return <AuthScreen onAuthenticated={handleAuthenticated} />;
  }

  return (
    <div className="layout">
      <aside className="rail">
        <div className="brand">Jornada do Meio</div>

        <nav className="rail-nav" aria-label="Filtros">
          <button
            type="button"
            className={filter === "all" ? "rail-link active" : "rail-link"}
            onClick={() => setFilter("all")}
          >
            <span>Todas</span>
            <span className="count">{counts.all}</span>
          </button>
          <button
            type="button"
            className={filter === "active" ? "rail-link active" : "rail-link"}
            onClick={() => setFilter("active")}
          >
            <span>Em andamento</span>
            <span className="count">{counts.active}</span>
          </button>
          <button
            type="button"
            className={filter === "completed" ? "rail-link active" : "rail-link"}
            onClick={() => setFilter("completed")}
          >
            <span>Concluídas</span>
            <span className="count">{counts.completed}</span>
          </button>

          <hr className="rail-sep" />

          <button
            type="button"
            className={filter === "worker-1" ? "rail-link mono active" : "rail-link mono"}
            onClick={() => setFilter("worker-1")}
          >
            <span>worker-1</span>
            <span className="count">{counts.w1}</span>
          </button>
          <button
            type="button"
            className={filter === "worker-2" ? "rail-link mono active" : "rail-link mono"}
            onClick={() => setFilter("worker-2")}
          >
            <span>worker-2</span>
            <span className="count">{counts.w2}</span>
          </button>
        </nav>

        <div className="rail-bottom">
          <div className="broker-line">
            <span className={queueStatus?.connected ? "dot ok" : "dot off"} aria-hidden="true" />
            <span>{queueStatus?.connected ? "RabbitMQ" : "Offline"}</span>
            {queueStatus?.connected && (
              <span className="mono broker-nums">
                {queueStatus.messages_ready}q · {queueStatus.active_consumers}w
              </span>
            )}
          </div>

          <div className="user-line">
            <span className="user-name">@{user.username}</span>
            <button type="button" className="link-btn" onClick={handleLogout}>
              Sair
            </button>
          </div>
        </div>
      </aside>

      <main className="content">
        <div className="wrap">
          {error && (
            <p className="error-msg" role="alert">
              {error}
            </p>
          )}

          <PromptBar
            prompt={prompt}
            setPrompt={setPrompt}
            style={style}
            setStyle={setStyle}
            mediaType={mediaType}
            setMediaType={setMediaType}
            onSubmitPrompt={handleSubmitPrompt}
            onSubmitBatch={handleSubmitBatch}
            busy={busy}
          />

          <JobGallery
            jobs={filteredJobs}
            onSelectJob={setSelectedJob}
            onReusePrompt={handleReusePrompt}
          />
        </div>
      </main>

      <ImageModal
        job={selectedJob}
        onClose={() => setSelectedJob(null)}
        onReusePrompt={handleReusePrompt}
      />
    </div>
  );
}
