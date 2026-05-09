import { useState, useMemo } from "react";

// ── Vérification force du mot de passe ─────────────────────────────────────
function checkPasswordStrength(pwd) {
  const rules = [
    { id: "length",    label: "Au moins 8 caractères",          ok: pwd.length >= 8 },
    { id: "upper",     label: "Une lettre majuscule (A-Z)",      ok: /[A-Z]/.test(pwd) },
    { id: "lower",     label: "Une lettre minuscule (a-z)",      ok: /[a-z]/.test(pwd) },
    { id: "number",    label: "Un chiffre (0-9)",                ok: /[0-9]/.test(pwd) },
    { id: "special",   label: "Un caractère spécial (!@#$...)",  ok: /[^A-Za-z0-9]/.test(pwd) },
  ];
  const score = rules.filter(r => r.ok).length;
  const level = score <= 1 ? "weak" : score <= 3 ? "medium" : score === 4 ? "good" : "strong";
  return { rules, score, level };
}

const LEVEL_CONFIG = {
  weak:   { label: "Faible",   color: "#e74c3c", bars: 1 },
  medium: { label: "Moyen",    color: "#e67e22", bars: 2 },
  good:   { label: "Bon",      color: "#3498db", bars: 3 },
  strong: { label: "Fort",     color: "#27ae60", bars: 4 },
};

// ── Barre de force visuelle ────────────────────────────────────────────────
function PasswordStrengthBar({ pwd }) {
  const { rules, level } = useMemo(() => checkPasswordStrength(pwd), [pwd]);
  const cfg = LEVEL_CONFIG[level];

  if (!pwd) return null;

  return (
    <div className="mb-3">
      {/* 4 segments de force */}
      <div className="flex gap-1 mb-1">
        {[1, 2, 3, 4].map(i => (
          <div
            key={i}
            className="h-1.5 flex-1 rounded-full transition-all duration-300"
            style={{
              backgroundColor: i <= cfg.bars ? cfg.color : "#e5e7eb",
            }}
          />
        ))}
      </div>

      {/* Label niveau */}
      <p className="text-xs font-medium mb-1.5" style={{ color: cfg.color }}>
        Mot de passe : {cfg.label}
      </p>

      {/* Règles */}
      <ul className="space-y-0.5">
        {rules.map(r => (
          <li key={r.id} className="flex items-center gap-1.5 text-xs">
            <span style={{ color: r.ok ? "#27ae60" : "#9ca3af" }}>
              {r.ok ? "✓" : "○"}
            </span>
            <span style={{ color: r.ok ? "#374151" : "#9ca3af" }}>
              {r.label}
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}

// ── AuthModal principal ────────────────────────────────────────────────────
export default function AuthModal({ open, onClose, mode = "login", onSubmit, dict }) {
  const [email,    setEmail]    = useState("");
  const [password, setPassword] = useState("");
  const [name,     setName]     = useState("");
  const [error,    setError]    = useState("");
  const [showPwd,  setShowPwd]  = useState(false);

  if (!open) return null;

  const { score, level } = checkPasswordStrength(password);
  const isSignup      = mode === "signup";
  const passwordValid = !isSignup || score === 5;  // strong = toutes les règles OK

  const submit = () => {
    setError("");

    // Vérification uniquement à l'inscription
    if (isSignup && !passwordValid) {
      setError("Le mot de passe ne respecte pas tous les critères de sécurité.");
      return;
    }

    onSubmit({ email, password, name });
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter") submit();
  };

  return (
    <div className="fixed inset-0 z-50 grid place-items-center bg-black/50">
      <div className="w-full max-w-md bg-white rounded-2xl p-6 shadow-xl">

        {/* Header */}
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold">
            {isSignup ? (dict?.signup ?? "S'inscrire") : (dict?.login ?? "Se connecter")}
          </h3>
          <button onClick={onClose} className="px-3 py-1 rounded-md bg-gray-100 hover:bg-gray-200">
            ✕
          </button>
        </div>

        {/* Nom (inscription seulement) */}
        {isSignup && (
          <input
            className="w-full mb-3 border rounded-md px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-400"
            placeholder={dict?.placeholders?.name ?? "Nom complet"}
            value={name}
            onChange={e => setName(e.target.value)}
            onKeyDown={handleKeyDown}
          />
        )}

        {/* Email */}
        <input
          className="w-full mb-3 border rounded-md px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-400"
          placeholder={dict?.placeholders?.email ?? "Email"}
          type="email"
          value={email}
          onChange={e => setEmail(e.target.value)}
          onKeyDown={handleKeyDown}
        />

        {/* Mot de passe avec œil */}
        <div className="relative mb-1">
          <input
            className="w-full border rounded-md px-3 py-2 pr-10 focus:outline-none focus:ring-2 focus:ring-blue-400"
            placeholder={dict?.placeholders?.password ?? "Mot de passe"}
            type={showPwd ? "text" : "password"}
            value={password}
            onChange={e => setPassword(e.target.value)}
            onKeyDown={handleKeyDown}
          />
          <button
            type="button"
            onClick={() => setShowPwd(v => !v)}
            className="absolute right-2 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600 text-lg"
            tabIndex={-1}
          >
            {showPwd ? "🙈" : "👁️"}
          </button>
        </div>

        {/* Indicateur de force — inscription seulement */}
        {isSignup && (
          <div className="mt-2">
            <PasswordStrengthBar pwd={password} />
          </div>
        )}

        {/* Message d'erreur */}
        {error && (
          <p className="text-sm text-red-500 mb-3 bg-red-50 border border-red-200 rounded-md px-3 py-2">
            ⚠️ {error}
          </p>
        )}

        {/* Bouton soumettre */}
        <button
          onClick={submit}
          disabled={isSignup && password.length > 0 && !passwordValid}
          className={`
            w-full py-2 rounded-xl font-semibold transition-all
            ${isSignup && password.length > 0 && !passwordValid
              ? "bg-gray-200 text-gray-400 cursor-not-allowed"
              : "bg-accent text-[#04202a] hover:opacity-90 cursor-pointer"
            }
          `}
        >
          {isSignup ? (dict?.signup ?? "S'inscrire") : (dict?.login ?? "Se connecter")}
        </button>

        {/* Indication sous le bouton à l'inscription */}
        {isSignup && password.length > 0 && !passwordValid && (
          <p className="text-xs text-center text-gray-400 mt-2">
            Complète tous les critères pour activer le bouton
          </p>
        )}

      </div>
    </div>
  );
}