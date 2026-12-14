import { useState } from "react";

const STYLES = [
  { value: "cinematic", label: "Cinematográfico" },
  { value: "photorealistic", label: "Fotorrealista" },
  { value: "cyberpunk", label: "Cyberpunk" },
  { value: "anime", label: "Anime" },
  { value: "oil_painting", label: "Óleo" },
  { value: "3d_render", label: "3D" },
];

const DEMO_BATCH = [
  { prompt: "Astronaut riding a glowing neon horse across Saturn rings", style: "cyberpunk" },
  { prompt: "Cozy Japanese ramen shop in rainy Tokyo street at midnight", style: "anime" },
  { prompt: "Futuristic glass library floating above emerald mountains", style: "cinematic" },
  { prompt: "Miniature steampunk owl crafted from brass and crystal gears", style: "3d_render" },
];

export function PromptBar({
  prompt,
  setPrompt,
  style,
  setStyle,
  mediaType,
  setMediaType,
  onSubmitPrompt,
  onSubmitBatch,
  busy,
}) {
  const [negativePrompt, setNegativePrompt] = useState("");
  const [showNeg, setShowNeg] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();
    const cleaned = prompt.trim().replace(/^\/imagine\s+/i, "");
    if (!cleaned) return;
    const ok = await onSubmitPrompt({
      prompt: cleaned,
      negative_prompt: negativePrompt.trim(),
      media_type: mediaType,
      style,
    });
    if (ok) {
      setPrompt("");
    }
  }

  return (
    <form className="composer" onSubmit={handleSubmit}>
      <div className="composer-main">
        <div className="media-switch" role="group" aria-label="Tipo">
          <button
            type="button"
            className={mediaType === "image" ? "switch-opt active" : "switch-opt"}
            onClick={() => setMediaType("image")}
          >
            Imagem
          </button>
          <button
            type="button"
            className={mediaType === "video" ? "switch-opt active" : "switch-opt"}
            onClick={() => setMediaType("video")}
          >
            Vídeo
          </button>
        </div>

        <input
          type="text"
          className="composer-input"
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          placeholder="O que você quer imaginar?"
          aria-label="Prompt"
          required
        />

        <button type="submit" className="btn-primary" disabled={busy}>
          {busy ? "Enviando..." : "Gerar"}
        </button>
      </div>

      <div className="composer-bar">
        <div className="style-list" role="group" aria-label="Estilo">
          {STYLES.map((item) => (
            <button
              key={item.value}
              type="button"
              className={style === item.value ? "pill active" : "pill"}
              onClick={() => setStyle(item.value)}
            >
              {item.label}
            </button>
          ))}
        </div>

        <div className="composer-right">
          <button
            type="button"
            className={showNeg ? "pill active mono" : "pill mono"}
            onClick={() => setShowNeg((v) => !v)}
          >
            --no
          </button>
          <button
            type="button"
            className="pill"
            disabled={busy}
            onClick={() => onSubmitBatch(DEMO_BATCH)}
          >
            Lote (4)
          </button>
        </div>
      </div>

      {showNeg && (
        <div className="neg-row">
          <input
            type="text"
            value={negativePrompt}
            onChange={(e) => setNegativePrompt(e.target.value)}
            placeholder="Evitar na imagem (ex: blurry, watermark, low quality)"
            aria-label="Prompt negativo"
          />
        </div>
      )}
    </form>
  );
}
