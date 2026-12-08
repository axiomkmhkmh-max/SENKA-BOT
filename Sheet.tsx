import React, { useEffect } from 'react';
import { X } from 'lucide-react';

// one bottom sheet for every panel: solid surface, gold hairline, title + close
export const Sheet: React.FC<{ title: string; onClose: () => void; children: React.ReactNode }> = ({ title, onClose, children }) => {
  useEffect(() => {
    const on = (e: KeyboardEvent) => { if (e.key === 'Escape') onClose(); };
    addEventListener('keydown', on);
    return () => removeEventListener('keydown', on);
  }, [onClose]);
  return (
    <div className="sh-wrap">
      <button type="button" className="sh-scrim" aria-label="Close" onClick={onClose} />
      <section className="sh" role="dialog" aria-modal="true" aria-label={title}>
        <div className="sh-grip" />
        <header className="sh-head">
          <h2>{title}</h2>
          <button type="button" className="sh-x" aria-label="Close" onClick={onClose}><X /></button>
        </header>
        <div className="sh-body">{children}</div>
      </section>
    </div>
  );
};
