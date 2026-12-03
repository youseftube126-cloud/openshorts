import React from 'react';

// The ids must exist in subtitles.CLIP_FORMATS: /api/process maps them to the
// burned caption style (a test checks the two lists stay in sync).
const FORMATS = [
    { id: 'podcast_vertical', name: 'Podcast' },
    { id: 'cinematic_kinetic', name: 'Cinematic' },
    { id: 'minimalist_word', name: 'Minimalist' },
    { id: 'deep_quote', name: 'Deep Quote' },
    { id: 'raw_motivational', name: 'Raw Motivational' },
    { id: 'two_speaker', name: '2 Speakers' },
];

export default function FormatSelector({ selected, onSelect, formats = [] }) {
    // Formats made in AI Format Studio. They carry their own style, which the
    // create request sends as `format_style`; the id is only a key.
    const items = [...FORMATS, ...formats.map((f) => ({ ...f, custom: true }))];
    return (
        <div className="w-full mt-4">
            <label className="block text-sm font-medium text-ink2 mb-2">Video Format</label>
            <div className="grid grid-cols-3 gap-2">
                {items.map((f) => (
                    <button
                        key={f.id}
                        type="button"
                        onClick={() => onSelect(f.id)}
                        title={f.custom ? 'Made in AI Format Studio' : undefined}
                        className={`p-2 text-xs rounded-lg border ${selected === f.id
                            ? 'border-brass bg-brass/10 text-ink font-semibold'
                            : 'border-rule text-muted'}`}
                    >
                        {f.name}
                        {f.custom && <span className="block text-[9px] text-brass mt-0.5">AI</span>}
                    </button>
                ))}
            </div>
            {selected && (
                <p className="mt-2 text-[11px] text-muted">
                    Captions will render in this look. Layout, cut and hook stay automatic.
                </p>
            )}
        </div>
    );
}
