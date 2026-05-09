import React from "react";
import MapResult from "./MapResult";
import DocumentResult from "./DocumentResult";
import NotificationBar from "./NotificationBar";
import TextToSpeech from "./TextToSpeech";

export default function MessageBubble({
  role, text, rtl = false,
  mapData = null, docData = null,
  conversationId = null, token = null,
  isLastAssistant = false, route = "rag",
  lang = "fr",
}) {
  const isUser = role === "user";
  const base         = "rounded-2xl px-5 py-4 text-base leading-relaxed break-words";
  const userCls      = `${base} self-end bg-gray-200 text-gray-800 shadow-sm max-w-[75%]`;
  const assistantCls = `${base} self-start bg-gray-100 text-gray-900 shadow-sm max-w-[80%]`;

  // ✅ FIX lang : "tn" → "fr" pour les composants UI
  const uiLang = lang === "ar" ? "ar" : "fr";

  const normalizedMap = React.useMemo(() => {
    if (!mapData) return null;
    const results = Array.isArray(mapData)
      ? mapData
      : (mapData.results || mapData.maps_results || []);
    if (results.length === 0) return null;

    // ✅ FIX placeType : prendre depuis mapData en priorité, pas depuis results[0].type
    const placeType = (Array.isArray(mapData) ? null : (mapData.placeType || mapData.place_type))
      || results.find(r => r.type && r.type !== "lieu")?.type
      || results[0]?.type
      || "lieu";

    const city = (Array.isArray(mapData) ? null : mapData.city)
      || results[0]?.city || "";

    return { results, placeType, city };
  }, [mapData]);

  const normalizedDocs = React.useMemo(() => {
    if (!docData) return null;
    if (Array.isArray(docData)) return docData.length > 0 ? docData : null;
    const arr = docData.documents || docData.results || [];
    return arr.length > 0 ? arr : null;
  }, [docData]);

  const isRagResponse = !isUser && route !== "maps" && route !== "documents" && role === "assistant";
  const showNotifBar  = isRagResponse && isLastAssistant && !!token;

  return (
    <div className={`w-full flex flex-col ${isUser ? "items-end" : "items-start"} ${rtl ? "direction-rtl" : ""}`}>

      {/* Bulle */}
      <div
        className={isUser ? userCls : assistantCls}
        style={{ whiteSpace: "pre-wrap", wordBreak: "break-word", minHeight: 48 }}
      >
        {text}
        {!isUser && <TextToSpeech text={text} lang={uiLang} />}
      </div>

      {/* Maps */}
      {!isUser && normalizedMap && (
        <MapResult
          results={normalizedMap.results}
          placeType={normalizedMap.placeType}
          city={normalizedMap.city}
        />
      )}

      {/* Documents — ✅ FIX lang : uiLang au lieu de lang */}
      {!isUser && normalizedDocs && (
        <DocumentResult documents={normalizedDocs} lang={uiLang} />
      )}

      {/* NotificationBar */}
      {showNotifBar && (
        <div className="mt-2 max-w-[80%]">
          <NotificationBar conversationId={conversationId} token={token} lang={uiLang} />
        </div>
      )}
    </div>
  );
}