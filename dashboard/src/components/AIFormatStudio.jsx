import React, { useState } from 'react';

const GROQ_KEY = 'vexxo_llm_key_v1';

function captionFields(data) {
    const c = data && data.captions && typeof data.captions === 'object'
        ? data.captions
        : (data || {});
    return {
        font: c.font || '—',
        size: c.size || (c.font_size ? `${c.font_size}px` : '—'),
        colors: [c.text_color || c.primary_color, c.highlight_color]
            .filter(Boolean).join(' / ') || '—',
        effect: c.effect || c.animation || '—',
    };
}

export default function AIFormatStudio({ geminiApiKey, onCreate }) {
    const [desc, setDesc] = useState('');
    const [loading, setLoading] = useState(false);
    const [result, setResult] = useState(null);
    const [error, setError] = useState(null);
    const handleGenerate = async () => {
        setLoading(true);
        setError(null);
        setResult(null);
        try {
            const key = geminiApiKey || localStorage.getItem('geminiKey_v1') || localStorage.getItem('gemini_key');
            const llmKey = localStorage.getItem(GROQ_KEY) || '';
            const res = await fetch('/api/vexxo/format_generate', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-Gemini-Key': key || '',
                    'X-Vexxo-Key': llmKey,
                },
                body: JSON.stringify({ description: desc })
            });
            // Same rules as CampaignWizard: a failed call can answer 200 with an
            // `error` string, a non-2xx reply carries `detail` in FastAPI, and
            // neither body has to be JSON.
            const data = await res.json().catch(() => ({}));
            const detail = typeof data.detail === 'string' ? data.detail : '';
            const message = detail || (typeof data.error === 'string' ? data.error : '')
                || (res.ok ? '' : `Request failed (HTTP ${res.status})`);
            if (message) {
                setError(message);
            } else if (!data.name) {
                setError('Empty response from server');
            } else {
                setResult(data);
                // Show it in the Video Format list below and select it, so the
                // next clip really renders with this look.
                if (onCreate) onCreate(data);
            }
        } catch (e) {
            setError(e.message);
        } finally {
            setLoading(false);
        }
    };
    const fields = result ? captionFields(result) : null;
    return (
        <div className="card p-4 mt-4">
            <textarea className="input-field text-xs w-full mb-2" rows={2} placeholder="عايز فورمات..." value={desc} onChange={e => setDesc(e.target.value)} />
            <button onClick={handleGenerate} disabled={loading || !desc} className="btn-primary w-full text-xs py-2">
                {loading ? 'Creating...' : 'Create Format'}
            </button>
            {error && <p className="mt-2 text-xs text-red-500">{error}</p>}
            {result && (
                <div className="mt-2 text-xs bg-paper2 p-2 rounded">
                    <p><strong>{result.name}</strong>{result.description ? ` — ${result.description}` : ''}</p>
                    <p><strong>Font:</strong> {fields.font} · <strong>Size:</strong> {fields.size}</p>
                    <p><strong>Colors:</strong> {fields.colors}</p>
                    <p><strong>Effect:</strong> {fields.effect}</p>
                    <p className="mt-1 text-brass">✓ Added to Video Format below — selected.</p>
                </div>
            )}
        </div>
    );
}
