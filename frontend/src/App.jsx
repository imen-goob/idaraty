import React, { useEffect, useMemo, useState, useRef } from "react";
import Sidebar from "./components/Sidebar.jsx";
import Header from "./components/Header.jsx";
import MessageBubble from "./components/MessageBubble.jsx";
import ChatInput from "./components/ChatInput.jsx";
import TypingIndicator from "./components/TypingIndicator.jsx";
import WelcomeMessage from "./components/WelcomeMessage.jsx";
import AuthModal from "./components/AuthModal.jsx";
import {
  sendMessage, login, signup,
  getConversations, getConversationMessages,
  deleteConversation
} from "./api/api.js";
import { LOCALES, tf } from "./i18n.js";

const detectLanguage = (t) =>
  ((t.match(/[\u0600-\u06FF]/g) || []).length > 3 ? "ar" : "fr");

// ── Helpers : construire mapData / docData depuis la réponse backend ────────
function buildMapData(data) {
  const results = data.maps_results || [];
  if (results.length === 0) return null;
  return {
    results,
    placeType: data.place_type || results[0]?.type || "lieu",
    city:      data.city       || results[0]?.city  || "",
  };
}

function buildDocData(data) {
  const docs = data.documents || [];
  return docs.length > 0 ? docs : null;
}

// ── Reconstruire depuis l'historique (maps_data JSON stocké en BD) ──────────
function parseStoredMapsData(mapsData) {
  if (!mapsData) return { mapData: null, docData: null, route: "rag" };
  try {
    const p = typeof mapsData === "string" ? JSON.parse(mapsData) : mapsData;
    const route = p.route || (p.type === "maps" ? "maps" : p.type === "documents" ? "documents" : "rag");

    const mapResults = p.maps || (p.type === "maps" ? p.results : null);
    const docResults = p.documents || (p.type === "documents" ? p.results : null);

    const mapData = mapResults?.length > 0
      ? { results: mapResults, placeType: mapResults[0]?.type || "lieu", city: mapResults[0]?.city || "" }
      : null;

    const docData = docResults?.length > 0 ? docResults : null;

    return { mapData, docData, route };
  } catch {
    return { mapData: null, docData: null, route: "rag" };
  }
}

export default function App() {
  const [lng, setLng]   = useState(localStorage.getItem("lng") || LOCALES.FR);
  const dict            = useMemo(() => tf(lng), [lng]);
  const [messages, setMessages]               = useState([]);
  const [input, setInput]                     = useState("");
  const [loading, setLoading]                 = useState(false);
  const [authOpen, setAuthOpen]               = useState(null);
  const [user,  setUser]  = useState(() => JSON.parse(localStorage.getItem("user") || "null"));
  const [token, setToken] = useState(() => localStorage.getItem("token") || "");
  const [conversations, setConversations]     = useState([]);
  const [currentConversationId, setCurrentConversationId] = useState(null);
  const conversationIdRef = useRef(null);
  const messagesEndRef    = useRef(null);
  const rtl = lng !== LOCALES.FR;

  useEffect(() => { conversationIdRef.current = currentConversationId; }, [currentConversationId]);
  useEffect(() => { localStorage.setItem("lng", lng); }, [lng]);
  useEffect(() => {
    if (token && user) loadConversations();
    else { setConversations([]); setMessages([]); setCurrentConversationId(null); }
  }, [token, user]);
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const loadConversations = async () => {
    try { setConversations(await getConversations(token)); }
    catch (e) { console.error(e); }
  };

  const loadConversationMessages = async (conversationId) => {
    try {
      const data     = await getConversationMessages(conversationId, token);
      const restored = data.messages.map((msg) => {
        if (msg.role !== "assistant") {
          return { role: msg.role, text: msg.content, route: "user" };
        }
        // ✅ Reconstruire mapData + docData depuis maps_data stocké en BD
        const { mapData, docData, route } = parseStoredMapsData(msg.maps_data);
        return { role: msg.role, text: msg.content, mapData, docData, route };
      });
      setMessages(restored);
      setCurrentConversationId(conversationId);
      conversationIdRef.current = conversationId;
    } catch (e) { console.error(e); }
  };

  const handleDeleteConversation = async (convId) => {
    try {
      await deleteConversation(convId, token);
      if (currentConversationId === convId) {
        setMessages([]); setCurrentConversationId(null);
        conversationIdRef.current = null;
      }
      await loadConversations();
    } catch (e) { console.error("Erreur suppression:", e); }
  };

  const onLangToggle = () =>
    setLng(lng === LOCALES.FR ? LOCALES.TN : LOCALES.FR);

  const doLogin = async ({ email, password }) => {
    try {
      const r = await login(email, password);
      setUser(r.user); setToken(r.access_token);
      localStorage.setItem("user", JSON.stringify(r.user));
      localStorage.setItem("token", r.access_token);
      setAuthOpen(null); await loadConversations();
    } catch (e) { alert(e.message); }
  };

  const doSignup = async ({ name, email, password }) => {
    try {
      const r = await signup(name, email, password);
      setUser(r.user); setToken(r.access_token);
      localStorage.setItem("user", JSON.stringify(r.user));
      localStorage.setItem("token", r.access_token);
      setAuthOpen(null); await loadConversations();
    } catch (e) { alert(e.message); }
  };

  const logout = () => {
    setUser(null); setToken(""); setMessages([]);
    setConversations([]); setCurrentConversationId(null);
    conversationIdRef.current = null;
    localStorage.removeItem("user"); localStorage.removeItem("token");
  };

  const newChat = () => {
    setMessages([]); setInput("");
    setCurrentConversationId(null);
    conversationIdRef.current = null;
  };

  const handleSendMessage = async () => {
    if (!input.trim()) return;
    if (!token) { alert(dict.errorAuth); setAuthOpen("login"); return; }

    const question     = input;
    const questionLang = detectLanguage(question);
    setMessages((prev) => [...prev, { text: question, role: "user", route: "user" }]);
    setInput("");
    setLoading(true);

    try {
      const data  = await sendMessage(question, conversationIdRef.current, questionLang, token);
      const route = data.route || "rag";

      if (!conversationIdRef.current && data.conversation_id) {
        conversationIdRef.current = data.conversation_id;
        setCurrentConversationId(data.conversation_id);
        await loadConversations();
      }

      const convId = conversationIdRef.current || data.conversation_id;

      // ✅ FIX : buildMapData + buildDocData pour TOUTES les routes
      // (simples ET hybrides : rag+docs, rag+maps, docs+maps, full)
      const mapData = buildMapData(data);
      const docData = buildDocData(data);

      setMessages((prev) => [...prev, {
        role: "assistant",
        text: data.response,
        route,
        mapData,   // null si pas de maps
        docData,   // null si pas de docs
        convId,
      }]);

    } catch (error) {
      setMessages((prev) => [...prev, {
        role: "assistant", route: "rag",
        text: `${dict.errorSend}: ${error.message}`,
        convId: conversationIdRef.current,
      }]);
    } finally {
      setLoading(false);
    }
  };

  const activeLang = lng === LOCALES.FR ? "fr" : "ar";

  return (
    <div className="flex h-screen bg-gradient-to-br from-blue-50 via-white to-cyan-50 overflow-hidden">
      <Sidebar
        dict={dict} newChat={newChat} conversations={conversations}
        onSelectConversation={(conv) => loadConversationMessages(conv.id)}
        onDeleteConversation={handleDeleteConversation}
        currentConversationId={currentConversationId}
        user={user} onOpenLogin={() => setAuthOpen("login")}
        onOpenSignup={() => setAuthOpen("signup")} onLogout={logout}
        onLangToggle={onLangToggle} lng={lng}
      />
      <div className="flex-1 flex flex-col overflow-hidden">
        <Header lng={lng} dict={dict} onLangToggle={onLangToggle}
          user={user} onOpenLogin={() => setAuthOpen("login")}
          onOpenSignup={() => setAuthOpen("signup")} onLogout={logout}
        />
        <div className="flex-1 overflow-y-auto px-4 md:px-8 py-6">
          <div className="max-w-4xl mx-auto space-y-4">
            {messages.length === 0 ? (
              <WelcomeMessage title={dict.hi} subtitle={dict.sub} lang={lng} />
            ) : (
              messages.map((m, i) => (
                <MessageBubble
                  key={i}
                  role={m.role}
                  text={m.text}
                  rtl={rtl}
                  mapData={m.mapData}
                  docData={m.docData}
                  route={m.route || "rag"}
                  conversationId={m.convId || currentConversationId}
                  token={token}
                  isLastAssistant={m.role === "assistant" && i === messages.length - 1}
                  lang={activeLang}
                />
              ))
            )}
            {loading && <TypingIndicator dict={dict} rtl={rtl} />}
            <div ref={messagesEndRef} />
          </div>
        </div>
        <div className="border-t border-gray-200 bg-white/80 backdrop-blur-sm px-4 md:px-8 py-4">
          <div className="max-w-4xl mx-auto">
            <ChatInput
              value={input} onChange={setInput} onSend={handleSendMessage}
              disabled={loading} dict={dict} rtl={rtl} lang={activeLang}
            />
          </div>
        </div>
      </div>
      {authOpen && (
        <AuthModal
          open={true} onClose={() => setAuthOpen(null)} mode={authOpen}
          onSubmit={authOpen === "login" ? doLogin : doSignup} dict={dict}
        />
      )}
    </div>
  );
}