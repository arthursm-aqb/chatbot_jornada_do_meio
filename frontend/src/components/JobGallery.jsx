const STATUS_TEXT = {
  QUEUED: "Na fila",
  PROCESSING: "Gerando",
  COMPLETED: "Pronto",
  FAILED: "Erro",
};

export function JobGallery({ jobs, onSelectJob, onReusePrompt }) {
  if (!jobs.length) {
    return (
      <div className="empty">
        <p>Nenhuma geração ainda.</p>
      </div>
    );
  }

  return (
    <section className="grid" aria-label="Galeria">
      {jobs.map((job) => (
        <article key={job.id} className="card">
          <div className="card-media">
            {job.video_url ? (
              <button
                type="button"
                className="media-btn"
                onClick={() => onSelectJob(job)}
                aria-label={job.prompt}
              >
                <video src={job.video_url} autoPlay loop muted playsInline />
              </button>
            ) : job.image_url ? (
              <button
                type="button"
                className="media-btn"
                onClick={() => onSelectJob(job)}
                aria-label={job.prompt}
              >
                <img src={job.image_url} alt={job.prompt} loading="lazy" />
              </button>
            ) : (
              <div className="media-pending">
                {job.status === "PROCESSING" && <span className="spinner" aria-hidden="true" />}
                <span className="pending-text">
                  {job.status === "QUEUED" && "Na fila..."}
                  {job.status === "PROCESSING" && (job.worker_id || "Gerando...")}
                  {job.status === "FAILED" && (job.error_message || "Falha ao gerar")}
                </span>
              </div>
            )}

            <div className="card-badges">
              {job.status !== "COMPLETED" && (
                <span className={`tag tag-${job.status.toLowerCase()}`}>
                  {STATUS_TEXT[job.status] || job.status}
                </span>
              )}
              {job.worker_id && <span className="tag mono">{job.worker_id}</span>}
              {job.media_type === "video" && job.video_url && <span className="tag">MP4</span>}
            </div>
          </div>

          <div className="card-foot">
            <p className="card-prompt" title={job.prompt}>
              {job.prompt}
            </p>
            <div className="card-meta">
              <span className="meta-muted">
                {job.style}
                {job.duration_seconds !== null ? ` · ${job.duration_seconds}s` : ""}
              </span>
              <button
                type="button"
                className="link-btn"
                onClick={() => onReusePrompt(job.prompt, job.style, job.media_type)}
              >
                Reusar
              </button>
            </div>
          </div>
        </article>
      ))}
    </section>
  );
}
