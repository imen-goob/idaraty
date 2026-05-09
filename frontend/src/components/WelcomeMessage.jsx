import React, { useEffect, useState } from "react";
import "./WelcomeMessage.css";
import logo from "./logo-idaraty.png";

const TIPS = {
  fr: [
    "💡 Demandez-moi une procédure administrative",
    "📍 Localiser une poste, banque ou hôpital",
    "📋 Télécharger un formulaire officiel",
    "🔔 Créer un rappel pour vos démarches",
    "🗣️ Parlez directement avec le microphone",
  ],
  ar: [
    "💡 اسألني عن أي إجراء إداري",
    "📍 ابحث عن بريد أو بنك أو مستشفى",
    "📋 تحميل استمارة رسمية",
    "🔔 إنشاء تذكير لمواعيدك الإدارية",
    "🗣️ تحدث مباشرة باستخدام الميكروفون",
  ],
  tn: [
    "💡 اسألني على أي إجراء إداري",
    "📍 لقّالك بريد، بنك أو سبيطار",
    "📋 حمّل استمارة رسمية",
    "🔔 عمل تذكير لمواعيدك",
    "🗣️ حكي مباشرة بالميكروفون",
  ],
};

const TAGS = {
  fr: ["🤖 IA RAG", "🗺️ Carte", "📄 Formulaires", "🔔 Rappels", "🎙️ Vocal"],
  ar: ["🤖 ذكاء اصطناعي", "🗺️ خرائط", "📄 استمارات", "🔔 تذكير", "🎙️ صوتي"],
  tn: ["🤖 ذكاء", "🗺️ خرايط", "📄 استمارات", "🔔 تذكير", "🎙️ صوت"],
};

export default function WelcomeMessage({ title, subtitle, lang = "fr" }) {
  const activeLang = TIPS[lang] ? lang : "fr";
  const isRtl      = activeLang === "ar" || activeLang === "tn";
  const tips       = TIPS[activeLang];
  const tags       = TAGS[activeLang];

  const [tipIndex, setTipIndex] = useState(0);
  const [visible,  setVisible]  = useState(true);

  useEffect(() => {
    setTipIndex(0);
    setVisible(true);
  }, [activeLang]);

  useEffect(() => {
    const iv = setInterval(() => {
      setVisible(false);
      setTimeout(() => {
        setTipIndex(i => (i + 1) % tips.length);
        setVisible(true);
      }, 400);
    }, 3000);
    return () => clearInterval(iv);
  }, [activeLang, tips.length]);

  return (
    <div className={`welcome-wrapper ${isRtl ? "rtl" : ""}`}>
      {/* ✅ LOGO iDaraty avec animations bounceIn + float */}
      <div className="welcome-icon">
        <img 
          src={logo} 
          alt="iDaraty" 
          className="w-20 h-20 object-contain"
        />
      </div>
      <h1 className="welcome-title">{title}<span className="welcome-wave"> 👋</span></h1>
      <p className="welcome-sub">{subtitle}</p>
      <div className="welcome-divider" />
      <div className={`welcome-tip ${visible ? "tip-visible" : "tip-hidden"}`}>
        {tips[tipIndex]}
      </div>
      <div className="welcome-tags">
        {tags.map((tag, i) => (
          <span key={i} className="welcome-tag">{tag}</span>
        ))}
      </div>
    </div>
  );
}