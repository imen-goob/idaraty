import { useState, useEffect, useRef } from "react";

/**
 * TextToSpeech — bouton 🔊 qui lit un message à voix haute
 * Détecte automatiquement FR ou AR selon le contenu du texte
 * Utilise l'API SpeechSynthesis native du navigateur (gratuit, aucune API)
 *
 * Props :
 *   text     — le texte à lire
 *   lang     — langue de l'interface ("fr" | "ar") comme fallback
 */
export default function TextToSpeech({ text, lang = "fr" }) {
  const [speaking,   setSpeaking]   = useState(false);
  const [supported,  setSupported]  = useState(true);
  const [paused,     setPaused]     = useState(false);
  const utteranceRef = useRef(null);

  useEffect(() => {
    if (!window.speechSynthesis) setSupported(false);
  }, []);

  useEffect(() => {
    return () => {
      if (window.speechSynthesis) window.speechSynthesis.cancel();
    };
  }, []);

  const detectLang = (txt) => {
    const arabicChars = (txt.match(/[\u0600-\u06FF]/g) || []).length;
    const ratio = arabicChars / txt.length;
    if (ratio > 0.2) return "ar-TN";
    return "fr-FR";
  };

  const findVoice = (langCode) => {
    const voices = window.speechSynthesis.getVoices();
    let voice = voices.find(v => v.lang === langCode);
    if (!voice) {
      const prefix = langCode.split("-")[0];
      voice = voices.find(v => v.lang.startsWith(prefix));
    }
    return voice || null;
  };

  const speak = () => {
    if (!window.speechSynthesis) return;

    if (speaking && !paused) {
      window.speechSynthesis.pause();
      setPaused(true);
      return;
    }
    if (paused) {
      window.speechSynthesis.resume();
      setPaused(false);
      return;
    }

    window.speechSynthesis.cancel();

    const detectedLang = detectLang(text);
    const utterance    = new SpeechSynthesisUtterance(text);
    utteranceRef.current = utterance;

    const startSpeaking = () => {
      const voice = findVoice(detectedLang);
      if (voice) utterance.voice = voice;

      utterance.lang   = detectedLang;
      utterance.rate   = detectedLang.startsWith("ar") ? 0.85 : 0.95;
      utterance.pitch  = 1.0;
      utterance.volume = 1.0;

      utterance.onstart = () => { setSpeaking(true); setPaused(false); };
      utterance.onend   = () => { setSpeaking(false); setPaused(false); };
      utterance.onerror = () => { setSpeaking(false); setPaused(false); };

      window.speechSynthesis.speak(utterance);
    };

    const voices = window.speechSynthesis.getVoices();
    if (voices.length === 0) {
      window.speechSynthesis.onvoiceschanged = () => {
        window.speechSynthesis.onvoiceschanged = null;
        startSpeaking();
      };
    } else {
      startSpeaking();
    }

    setSpeaking(true);
  };

  const stop = () => {
    window.speechSynthesis.cancel();
    setSpeaking(false);
    setPaused(false);
  };

  if (!supported || !text) return null;

  const isAr = detectLang(text).startsWith("ar");

  return (
    <div className="flex items-center gap-1 mt-1">
      {/* Bouton principal lecture / pause */}
      <button
        onClick={speak}
        title={
          paused   ? "Reprendre la lecture" :
          speaking ? "Pause" :
          isAr     ? "استمع للرد" : "Écouter la réponse"
        }
        className={`
          flex items-center justify-center w-7 h-7 rounded-full
          transition-all duration-200 focus:outline-none
          ${speaking && !paused
            ? "bg-blue-500 text-white shadow-md animate-pulse"
            : "bg-gray-100 hover:bg-blue-50 text-gray-400 hover:text-blue-500"
          }
        `}
      >
        {paused ? (
          <svg className="w-3.5 h-3.5 ml-0.5" viewBox="0 0 24 24" fill="currentColor">
            <path d="M8 5v14l11-7z"/>
          </svg>
        ) : speaking ? (
          <svg className="w-3.5 h-3.5" viewBox="0 0 24 24" fill="currentColor">
            <rect x="6" y="4" width="4" height="16"/><rect x="14" y="4" width="4" height="16"/>
          </svg>
        ) : (
          <svg className="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none"
            stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/>
            <path d="M15.54 8.46a5 5 0 0 1 0 7.07"/>
            <path d="M19.07 4.93a10 10 0 0 1 0 14.14"/>
          </svg>
        )}
      </button>

      {/* Bouton stop visible pendant la lecture */}
      {speaking && (
        <button
          onClick={stop}
          title="Arrêter"
          className="flex items-center justify-center w-7 h-7 rounded-full
            bg-red-50 hover:bg-red-100 text-red-400 hover:text-red-600
            transition-all duration-200 focus:outline-none"
        >
          <svg className="w-3 h-3" viewBox="0 0 24 24" fill="currentColor">
            <rect x="4" y="4" width="16" height="16" rx="2"/>
          </svg>
        </button>
      )}

      {/* Indicateur langue détectée */}
      {speaking && (
        <span className="text-xs text-blue-400 font-medium">
          {isAr ? "🔊 عربي" : "🔊 FR"}
        </span>
      )}
    </div>
  );
}