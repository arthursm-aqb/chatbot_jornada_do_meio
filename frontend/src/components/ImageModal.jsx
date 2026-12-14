import { useEffect, useRef, useState } from "react";

let supportsDisplayTransition;
function canTransitionDisplay() {
  if (supportsDisplayTransition !== undefined) return supportsDisplayTransition;
  if (!window.CSS?.supports?.("transition-behavior", "allow-discrete") || !document.body) {
    return false;
  }
  const probe = document.createElement("div");
  probe.style.cssText = "transition: display 1s allow-discrete !important; display: block;";
  document.body.appendChild(probe);
  getComputedStyle(probe).display;
  probe.style.display = "none";
  supportsDisplayTransition = getComputedStyle(probe).display === "block";
  probe.remove();
  return supportsDisplayTransition;
}

function supportsTopLayerExit() {
  return Boolean(window.CSS?.supports?.("overlay", "auto") && canTransitionDisplay());
}

async function closeTopLayer(element) {
  if (!supportsTopLayerExit()) {
    element.setAttribute("data-closing", "");
    const animations = element.getAnimations({ subtree: true });
    if (animations.length > 0) {
      await Promise.race([
        Promise.allSettled(animations.map((a) => a.finished)),
        new Promise((r) => setTimeout(r, 400)),
      ]);
    }
    if (!element.hasAttribute("data-closing")) return;
    element.removeAttribute("data-closing");
  }
  element.close();
}

export function ImageModal({ job, onClose, onReusePrompt }) {
  const dialogRef = useRef(null);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;

    if (job && !dialog.open) {
      dialog.removeAttribute("data-closing");
      dialog.showModal();
      setCopied(false);
    } else if (!job && dialog.open) {
      closeTopLayer(dialog);
    }
  }, [job]);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;

    const handleClose = () => {
      dialog.returnValue = "";
      onClose();
    };

    const handleCancel = (event) => {
      if (!supportsTopLayerExit()) {
        event.preventDefault();
        closeTopLayer(dialog);
      }
    };

    dialog.addEventListener("close", handleClose);
    dialog.addEventListener("cancel", handleCancel);

    let cleanupFallback = () => {};
    if (!("closedBy" in HTMLDialogElement.prototype)) {
      const outside = (e) => {
        const rect = dialog.getBoundingClientRect();
        return (
          e.clientX < rect.left ||
          e.clientX > rect.right ||
          e.clientY < rect.top ||
          e.clientY > rect.bottom
        );
      };
      let pressedOutside = false;
      const onPointerDown = (e) => {
        pressedOutside = outside(e);
      };
      const onPointerUp = (e) => {
        if (pressedOutside && outside(e)) closeTopLayer(dialog);
      };
      dialog.addEventListener("pointerdown", onPointerDown);
      dialog.addEventListener("pointerup", onPointerUp);
      cleanupFallback = () => {
        dialog.removeEventListener("pointerdown", onPointerDown);
        dialog.removeEventListener("pointerup", onPointerUp);
      };
    }

    return () => {
      dialog.removeEventListener("close", handleClose);
      dialog.removeEventListener("cancel", handleCancel);
      cleanupFallback();
    };
  }, [onClose]);

  async function handleCopy() {
    if (!job?.prompt) return;
    try {
      await navigator.clipboard.writeText(job.prompt);
      setCopied(true);
      setTimeout(() => setCopied(false), 1600);
    } catch {
      // ignore
    }
  }

  return (
    <dialog
      ref={dialogRef}
      className="modal"
      closedby="any"
      aria-labelledby="modal-prompt-title"
    >
      {job && (
        <div className="modal-grid">
          <div className="modal-media">
            {job.video_url ? (
              <video src={job.video_url} controls autoPlay loop playsInline />
            ) : (
              job.image_url && <img src={job.image_url} alt={job.prompt} />
            )}
          </div>

          <div className="modal-side">
            <div className="modal-top">
              <h1 id="modal-prompt-title" className="modal-prompt">
                {job.prompt}
              </h1>
              <button
                type="button"
                className="btn-close"
                autoFocus
                onClick={() => dialogRef.current && closeTopLayer(dialogRef.current)}
                aria-label="Fechar"
              >
                ✕
              </button>
            </div>

            {job.negative_prompt && (
              <p className="modal-neg">
                <span className="mono">--no</span> {job.negative_prompt}
              </p>
            )}

            <dl className="modal-meta">
              <div>
                <dt>Worker</dt>
                <dd className="mono">{job.worker_id || "—"}</dd>
              </div>
              <div>
                <dt>Estilo</dt>
                <dd>{job.style}</dd>
              </div>
              <div>
                <dt>Modelo</dt>
                <dd className="mono">
                  {job.media_type === "video" ? "wan2.1-1.3b" : "flux.1-schnell"}
                </dd>
              </div>
              <div>
                <dt>Tempo</dt>
                <dd className="mono">
                  {job.duration_seconds !== null ? `${job.duration_seconds}s` : "—"}
                </dd>
              </div>
            </dl>

            <div className="modal-actions">
              {job.video_url ? (
                <a
                  href={job.video_url}
                  download={`jornada-do-meio-${job.id}.mp4`}
                  className="btn-primary"
                >
                  Baixar MP4
                </a>
              ) : (
                job.image_url && (
                  <a
                    href={job.image_url}
                    download={`jornada-do-meio-${job.id}.png`}
                    className="btn-primary"
                  >
                    Baixar PNG
                  </a>
                )
              )}
              <button type="button" className="btn-subtle" onClick={handleCopy}>
                {copied ? "Copiado" : "Copiar"}
              </button>
              <button
                type="button"
                className="btn-subtle"
                onClick={() => {
                  onReusePrompt(job.prompt, job.style, job.media_type);
                  if (dialogRef.current) closeTopLayer(dialogRef.current);
                }}
              >
                Reusar
              </button>
            </div>
          </div>
        </div>
      )}
    </dialog>
  );
}
