import React, { useState } from 'react';
import { Key, Eye, EyeOff, Check } from 'lucide-react';

// The three text panels (Format Studio, Campaign Wizard, AI Observer) use a
// free OpenAI-compatible model instead of Gemini. The key stays in this
// browser; the panels send it as X-Vexxo-Key, and the server bridges it to
// VEXXO_LLM_API_KEY for that request only.
const STORAGE = 'vexxo_llm_key_v1';

export default function GroqKeyInput() {
    const [key, setKey] = useState(() => localStorage.getItem(STORAGE) || '');
    const [isVisible, setIsVisible] = useState(false);
    const [isSaved, setIsSaved] = useState(!!(localStorage.getItem(STORAGE) || ''));

    const handleSave = () => {
        const value = key.trim();
        if (!value) return;
        localStorage.setItem(STORAGE, value);
        setIsSaved(true);
    };

    return (
        <div className="card p-4 sm:p-6 mt-8 animate-fade">
            <div className="flex items-center gap-3 mb-4">
                <div className="p-2 bg-paper3 rounded-input text-brass">
                    <Key size={18} />
                </div>
                <div>
                    <h2 className="font-display lowercase text-lg text-ink">Groq API Key</h2>
                    <p className="text-[11px] text-muted">Free · only for the AI text panels</p>
                </div>
            </div>

            <div className="flex flex-col sm:flex-row gap-3">
                <div className="relative sm:flex-1">
                    <input
                        type={isVisible ? 'text' : 'password'}
                        value={key}
                        onChange={(e) => {
                            setKey(e.target.value);
                            setIsSaved(false);
                        }}
                        placeholder="gsk_..."
                        className="input-field pr-12 font-mono"
                    />
                    <button
                        onClick={() => setIsVisible(!isVisible)}
                        className="absolute right-3 top-1/2 -translate-y-1/2 text-muted hover:text-ink transition-colors"
                    >
                        {isVisible ? <EyeOff size={18} /> : <Eye size={18} />}
                    </button>
                </div>
                <button
                    onClick={handleSave}
                    disabled={!key || isSaved}
                    className={isSaved ? 'badge-ok px-4 cursor-default' : 'btn-primary'}
                >
                    {isSaved ? <><Check size={14} /> Ready</> : 'Set Key'}
                </button>
            </div>
            <p className="mt-3 text-xs text-muted">
                Format Studio, Campaign Wizard and AI Observer use this key instead of Gemini
                (video analysis and clip cutting still use Gemini).
                <br />
                <a
                    href="https://console.groq.com/keys"
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-brass hover:underline mt-1 inline-block"
                >
                    Get a free Groq API key here →
                </a>
            </p>
        </div>
    );
}
