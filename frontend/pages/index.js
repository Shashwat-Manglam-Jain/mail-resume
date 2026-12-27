import { useState, useEffect, useRef } from "react";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

const EMPTY_FORM = {
  to_email: "",
  cc_emails: "",
  hr_name: "",
  company_name: "",
  role_key: "ai_ml_data_science",
  role_title: "",
  experience_years: 4,
  template_style: "highlights",
  custom_subject: "",
  custom_body: "",
};

function loadDefaults() {
  try {
    return JSON.parse(localStorage.getItem("emailDefaults") || "{}");
  } catch { return {}; }
}

function saveDefaultsToStorage(defaults) {
  localStorage.setItem("emailDefaults", JSON.stringify(defaults));
}

// ── Auth helpers ──────────────────────────────────────────────────────
function getTokens() {
  try {
    return JSON.parse(localStorage.getItem("auth_tokens") || "null");
  } catch { return null; }
}

function saveTokens(tokens) {
  localStorage.setItem("auth_tokens", JSON.stringify(tokens));
}

function clearTokens() {
  localStorage.removeItem("auth_tokens");
}

async function tryRefresh() {
  const tokens = getTokens();
  if (!tokens?.refresh_token) return false;
  try {
    const r = await fetch(`${API}/auth/refresh`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: tokens.refresh_token }),
    });
    if (!r.ok) return false;
    const data = await r.json();
    saveTokens({ ...tokens, access_token: data.access_token });
    return true;
  } catch { return false; }
}

async function apiFetch(url, opts = {}) {
  const tokens = getTokens();
  const headers = { ...(opts.headers || {}) };
  if (tokens?.access_token) {
    headers["Authorization"] = `Bearer ${tokens.access_token}`;
  }
  let r = await fetch(url, { ...opts, headers });
  if (r.status === 401 && tokens?.refresh_token) {
    const refreshed = await tryRefresh();
    if (refreshed) {
      const newTokens = getTokens();
      headers["Authorization"] = `Bearer ${newTokens.access_token}`;
      r = await fetch(url, { ...opts, headers });
    }
  }
  return r;
}

async function apiFetchForm(url, formData) {
  const tokens = getTokens();
  const headers = {};
  if (tokens?.access_token) {
    headers["Authorization"] = `Bearer ${tokens.access_token}`;
  }
  let r = await fetch(url, { method: "POST", headers, body: formData });
  if (r.status === 401 && tokens?.refresh_token) {
    const refreshed = await tryRefresh();
    if (refreshed) {
      const newTokens = getTokens();
      headers["Authorization"] = `Bearer ${newTokens.access_token}`;
      r = await fetch(url, { method: "POST", headers, body: formData });
    }
  }
  return r;
}

export default function Home() {
  const [authChecked, setAuthChecked] = useState(false);
  const [authRequired, setAuthRequired] = useState(false);
  const [loggedIn, setLoggedIn] = useState(false);
  const [loginPassword, setLoginPassword] = useState("");
  const [loginError, setLoginError] = useState("");
  const [loginLoading, setLoginLoading] = useState(false);

  const [tab, setTab] = useState("send");
  const [flash, setFlash] = useState(null);

  const [profile, setProfile] = useState({});
  const [roles, setRoles] = useState([]);
  const [allRoles, setAllRoles] = useState([]);
  const [form, setForm] = useState(EMPTY_FORM);
  const [validating, setValidating] = useState(false);
  const [validation, setValidation] = useState(null);
  const [showCC, setShowCC] = useState(false);
  const [loadingPreview, setLoadingPreview] = useState(false);
  const [directSending, setDirectSending] = useState(false);
  const [uploadedResume, setUploadedResume] = useState(null);
  const autoLoadRef = useRef(null);

  const [templateStyle, setTemplateStyle] = useState("highlights");
  const [templateStyles, setTemplateStyles] = useState([
    { key: "simple", label: "Simple" },
    { key: "formal", label: "Formal" },
    { key: "highlights", label: "With Highlights" },
    { key: "direct", label: "Direct" },
  ]);

  const [selectedRole, setSelectedRole] = useState(null);
  const [roleDetail, setRoleDetail] = useState(null);
  const [savingRole, setSavingRole] = useState(false);
  const [newRoleForm, setNewRoleForm] = useState({ key: "", title: "" });
  const [showNewRole, setShowNewRole] = useState(false);
  const [builderExpYears, setBuilderExpYears] = useState(4);

  const [settingsForm, setSettingsForm] = useState({});
  const [savingSettings, setSavingSettings] = useState(false);
  const [defaultsChanged, setDefaultsChanged] = useState(false);

  const [jdText, setJdText] = useState("");
  const [jdExpYears, setJdExpYears] = useState(4);
  const [jdGenerating, setJdGenerating] = useState(false);
  const [jdResult, setJdResult] = useState(null);
  const [jdError, setJdError] = useState(null);
  const [aiConfigured, setAiConfigured] = useState(null);

  const hasDbRoles = roles.length > 0;

  // ── Auth check on mount ─────────────────────────────────────────────
  useEffect(() => {
    fetch(`${API}/auth/status`).then(r => r.json()).then(d => {
      setAuthRequired(d.auth_required);
      if (!d.auth_required) {
        setLoggedIn(true);
      } else {
        const tokens = getTokens();
        if (tokens?.access_token) setLoggedIn(true);
        else setLoggedIn(false);
      }
      setAuthChecked(true);
    }).catch(() => { setAuthChecked(true); setLoggedIn(true); });
  }, []);

  async function handleLogin(e) {
    e.preventDefault();
    setLoginLoading(true); setLoginError("");
    try {
      const r = await fetch(`${API}/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ password: loginPassword }),
      });
      if (!r.ok) {
        const err = await r.json().catch(() => ({}));
        throw new Error(err.detail || "Login failed");
      }
      const tokens = await r.json();
      saveTokens(tokens);
      setLoggedIn(true);
      setLoginPassword("");
    } catch (err) { setLoginError(err.message); }
    finally { setLoginLoading(false); }
  }

  function handleLogout() {
    clearTokens();
    setLoggedIn(false);
  }

  function showFlash(msg, err = false) {
    setFlash({ msg, err });
    setTimeout(() => setFlash(null), 4000);
  }

  // ── Initial Load ───────────────────────────────────────────────────
  useEffect(() => {
    if (!loggedIn) return;
    apiFetch(`${API}/profile`).then(r => r.ok ? r.json() : null).then(d => {
      if (d) { setProfile(d); setSettingsForm(d); }
    }).catch(() => {});

    apiFetch(`${API}/roles`).then(r => r.ok ? r.json() : []).then(data => {
      const list = Array.isArray(data) ? data : [];
      setRoles(list);
    }).catch(() => {});

    apiFetch(`${API}/roles?all=true`).then(r => r.ok ? r.json() : []).then(data => {
      setAllRoles(Array.isArray(data) ? data : []);
    }).catch(() => {});

    apiFetch(`${API}/template-styles`).then(r => r.ok ? r.json() : []).then(data => {
      if (Array.isArray(data) && data.length) setTemplateStyles(data);
    }).catch(() => {});
  }, [loggedIn]);

  // ── Apply defaults once roles load ─────────────────────────────────
  useEffect(() => {
    if (!roles.length) return;
    const saved = loadDefaults();
    const defaultRole = saved.roleKey && roles.find(r => r.key === saved.roleKey)
      ? saved.roleKey
      : (roles.find(r => r.key === "python_developer") || roles[0])?.key || "";
    const defaultExp = saved.expYears ? parseInt(saved.expYears, 10) : 4;
    const defaultStyle = saved.templateStyle || "simple";
    const role = roles.find(r => r.key === defaultRole);

    setForm(f => ({
      ...f,
      role_key: defaultRole,
      role_title: role?.title || "",
      experience_years: defaultExp,
      template_style: defaultStyle,
    }));
    setTemplateStyle(defaultStyle);
    if (defaultRole) autoLoadTemplate(defaultRole, defaultStyle, defaultExp);
  }, [roles]);

  // ── Template Preview ───────────────────────────────────────────────
  function autoLoadTemplate(roleKey, style, expYears, delay) {
    if (!roleKey) return;
    if (autoLoadRef.current) clearTimeout(autoLoadRef.current);
    autoLoadRef.current = setTimeout(async () => {
      setLoadingPreview(true);
      try {
        const r = await apiFetch(`${API}/message-preview`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            role_key: roleKey,
            role_title: form.role_title,
            hr_name: form.hr_name,
            company_name: form.company_name,
            experience_years: expYears ?? form.experience_years ?? 4,
            template_style: style ?? templateStyle ?? "simple",
          }),
        });
        if (r.ok) {
          const data = await r.json();
          setForm(f => ({ ...f, custom_subject: data.subject, custom_body: data.body }));
        }
      } catch {}
      finally { setLoadingPreview(false); }
    }, delay ?? 100);
  }

  async function validateEmail(email) {
    if (!email) return;
    setValidating(true); setValidation(null);
    try {
      const r = await apiFetch(`${API}/validate-email`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, skip_smtp: false }),
      });
      if (r.ok) setValidation(await r.json());
    } catch {} finally { setValidating(false); }
  }

  function updateForm(field, value) {
    setForm(f => ({ ...f, [field]: value }));
    if (field === "role_key") {
      const role = roles.find(r => r.key === value);
      if (role) setForm(f => ({ ...f, role_key: value, role_title: role.title }));
      autoLoadTemplate(value, templateStyle, form.experience_years);
    }
    if (field === "experience_years") {
      autoLoadTemplate(form.role_key, templateStyle, value);
    }
    if (field === "hr_name" || field === "company_name") {
      autoLoadTemplate(form.role_key, templateStyle, form.experience_years, 800);
    }
    if (field === "to_email") setValidation(null);
  }

  function changeTemplateStyle(style) {
    setTemplateStyle(style);
    setForm(f => ({ ...f, template_style: style }));
    autoLoadTemplate(form.role_key, style, form.experience_years);
  }

  // ── Send Email ─────────────────────────────────────────────────────
  async function sendDirect(e) {
    e.preventDefault();
    if (!form.to_email) { showFlash("Please enter a recipient email.", true); return; }
    if (!form.role_key && !form.role_title) { showFlash("Please select a role.", true); return; }
    if (!form.custom_subject || !form.custom_body) { showFlash("Please wait for the template to load.", true); return; }
    setDirectSending(true);
    try {
      const fd = new FormData();
      fd.append("to_email", form.to_email);
      fd.append("cc_emails", form.cc_emails || "");
      fd.append("hr_name", form.hr_name || "");
      fd.append("company_name", form.company_name || "");
      fd.append("role_key", form.role_key || form.role_title.toLowerCase().replace(/\s+/g, "_"));
      fd.append("experience_years", String(form.experience_years || 4));
      fd.append("custom_subject", form.custom_subject);
      fd.append("custom_body", form.custom_body);
      fd.append("template_style", templateStyle);
      if (uploadedResume) fd.append("resume_file", uploadedResume);

      const r = await apiFetch(`${API}/send-direct`, { method: "POST", body: fd });
      const result = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(result.detail || "Send failed.");
      const resumeType = result.resume === "uploaded" ? " (uploaded resume)" : " (generated resume)";
      showFlash(`Email queued for ${form.to_email}!${resumeType}`);
      setForm(f => ({ ...EMPTY_FORM, role_key: f.role_key, role_title: f.role_title, experience_years: f.experience_years, template_style: f.template_style }));
      setValidation(null); setShowCC(false);
      autoLoadTemplate(form.role_key, templateStyle, form.experience_years);
    } catch (err) { showFlash(err.message, true); }
    finally { setDirectSending(false); }
  }

  // ── Settings ───────────────────────────────────────────────────────
  function saveDefaults() {
    saveDefaultsToStorage({
      roleKey: form.role_key,
      expYears: form.experience_years,
      templateStyle: templateStyle,
    });
    setDefaultsChanged(false);
    showFlash("Defaults saved! These will be pre-filled next time.");
  }

  async function saveSettings() {
    setSavingSettings(true);
    try {
      const r = await apiFetch(`${API}/profile`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(settingsForm),
      });
      if (!r.ok) throw new Error("Save failed.");
      const data = await r.json();
      setProfile(data);
      showFlash("Profile saved!");
    } catch (err) { showFlash(err.message, true); }
    finally { setSavingSettings(false); }
  }

  // ── Resume Builder ─────────────────────────────────────────────────
  function fetchRolesList() {
    apiFetch(`${API}/roles?all=true`).then(r => r.ok ? r.json() : []).then(data => {
      setAllRoles(Array.isArray(data) ? data : []);
    }).catch(() => {});
  }

  async function fetchRoleDetail(key) {
    if (!key) { setRoleDetail(null); return; }
    try {
      const r = await apiFetch(`${API}/roles/${key}`);
      if (r.ok) {
        const data = await r.json();
        if (data.skills && !Array.isArray(data.skills)) {
          data.skills = Object.entries(data.skills).map(([category, skills]) => ({ category, skills }));
        }
        setRoleDetail(data);
      }
    } catch { showFlash("Failed to load role details.", true); }
  }

  useEffect(() => {
    if (tab === "resume" && roles.length && !selectedRole) setSelectedRole(roles[0].key);
  }, [tab, roles, selectedRole]);

  useEffect(() => {
    if (selectedRole) fetchRoleDetail(selectedRole);
    else setRoleDetail(null);
  }, [selectedRole]);

  function updateRoleField(field, value) {
    setRoleDetail(d => d ? { ...d, [field]: value } : d);
  }

  async function saveBasicInfo() {
    if (!roleDetail) return;
    setSavingRole(true);
    try {
      const r = await apiFetch(`${API}/roles/${selectedRole}`, {
        method: "PUT", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ title: roleDetail.title, summary: roleDetail.summary, previous_title: roleDetail.previous_title, coursework: roleDetail.coursework }),
      });
      if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || "Save failed.");
      showFlash("Basic info saved.");
      fetchRolesList(); fetchRoleDetail(selectedRole);
    } catch (err) { showFlash(err.message, true); }
    finally { setSavingRole(false); }
  }

  async function saveSkills() {
    if (!roleDetail) return;
    setSavingRole(true);
    try {
      const skills = (roleDetail.skills || []).map(s => ({ category: s.category, skills: Array.isArray(s.skills) ? s.skills : [] }));
      const r = await apiFetch(`${API}/roles/${selectedRole}/skills`, {
        method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(skills),
      });
      if (!r.ok) throw new Error("Save failed.");
      showFlash("Skills saved.");
      fetchRoleDetail(selectedRole);
    } catch (err) { showFlash(err.message, true); }
    finally { setSavingRole(false); }
  }

  function updateSkillCategory(index, field, value) {
    setRoleDetail(d => {
      if (!d) return d;
      const skills = [...(d.skills || [])];
      skills[index] = { ...skills[index], [field]: value };
      return { ...d, skills };
    });
  }
  function addSkillCategory() { setRoleDetail(d => d ? { ...d, skills: [...(d.skills || []), { category: "", skills: [] }] } : d); }
  function removeSkillCategory(index) { setRoleDetail(d => { if (!d) return d; const skills = [...(d.skills || [])]; skills.splice(index, 1); return { ...d, skills }; }); }

  async function saveClients() {
    if (!roleDetail) return;
    setSavingRole(true);
    try {
      const payload = (roleDetail.clients || []).map(c => ({
        position_index: c.position_index, bullets: c.bullets || [],
        client_name: c.client_name, client_location: c.client_location, min_years: c.min_years,
      }));
      const r = await apiFetch(`${API}/roles/${selectedRole}/experience`, {
        method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload),
      });
      if (!r.ok) throw new Error("Save failed.");
      showFlash("Project experience saved.");
      fetchRoleDetail(selectedRole);
    } catch (err) { showFlash(err.message, true); }
    finally { setSavingRole(false); }
  }

  function updateClientBullet(ci, bi, val) {
    setRoleDetail(d => { if (!d) return d; const clients = [...(d.clients || [])]; const bullets = [...clients[ci].bullets]; bullets[bi] = val; clients[ci] = { ...clients[ci], bullets }; return { ...d, clients }; });
  }
  function addClientBullet(ci) {
    setRoleDetail(d => { if (!d) return d; const clients = [...(d.clients || [])]; clients[ci] = { ...clients[ci], bullets: [...clients[ci].bullets, ""] }; return { ...d, clients }; });
  }
  function removeClientBullet(ci, bi) {
    setRoleDetail(d => { if (!d) return d; const clients = [...(d.clients || [])]; const bullets = [...clients[ci].bullets]; bullets.splice(bi, 1); clients[ci] = { ...clients[ci], bullets }; return { ...d, clients }; });
  }

  async function saveAchievements() {
    if (!roleDetail) return;
    setSavingRole(true);
    try {
      const r = await apiFetch(`${API}/roles/${selectedRole}/achievements`, {
        method: "PUT", headers: { "Content-Type": "application/json" },
        body: JSON.stringify(roleDetail.achievements || []),
      });
      if (!r.ok) throw new Error("Save failed.");
      showFlash("Achievements saved.");
      fetchRoleDetail(selectedRole);
    } catch (err) { showFlash(err.message, true); }
    finally { setSavingRole(false); }
  }
  function updateAchievement(i, val) { setRoleDetail(d => { if (!d) return d; const a = [...(d.achievements || [])]; a[i] = val; return { ...d, achievements: a }; }); }
  function addAchievement() { setRoleDetail(d => d ? { ...d, achievements: [...(d.achievements || []), ""] } : d); }
  function removeAchievement(i) { setRoleDetail(d => { if (!d) return d; const a = [...(d.achievements || [])]; a.splice(i, 1); return { ...d, achievements: a }; }); }

  async function saveFocus() {
    if (!roleDetail) return;
    setSavingRole(true);
    try {
      const r = await apiFetch(`${API}/roles/${selectedRole}/focus`, {
        method: "PUT", headers: { "Content-Type": "application/json" },
        body: JSON.stringify(roleDetail.focus || []),
      });
      if (!r.ok) throw new Error("Save failed.");
      showFlash("Focus areas saved.");
      fetchRoleDetail(selectedRole);
    } catch (err) { showFlash(err.message, true); }
    finally { setSavingRole(false); }
  }
  function updateFocusItem(i, val) { setRoleDetail(d => { if (!d) return d; const f = [...(d.focus || [])]; f[i] = val; return { ...d, focus: f }; }); }
  function addFocusItem() { setRoleDetail(d => d ? { ...d, focus: [...(d.focus || []), ""] } : d); }
  function removeFocusItem(i) { setRoleDetail(d => { if (!d) return d; const f = [...(d.focus || [])]; f.splice(i, 1); return { ...d, focus: f }; }); }

  async function createRole() {
    if (!newRoleForm.key || !newRoleForm.title) { showFlash("Key and title are required.", true); return; }
    setSavingRole(true);
    try {
      const r = await apiFetch(`${API}/roles`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ key: newRoleForm.key, title: newRoleForm.title, summary: "", previous_title: "", coursework: "" }),
      });
      if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || "Create failed.");
      showFlash("Role created.");
      setNewRoleForm({ key: "", title: "" }); setShowNewRole(false);
      fetchRolesList(); setSelectedRole(newRoleForm.key);
    } catch (err) { showFlash(err.message, true); }
    finally { setSavingRole(false); }
  }

  async function deleteSelectedRole() {
    if (!selectedRole || !confirm(`Delete role "${selectedRole}"?`)) return;
    setSavingRole(true);
    try {
      const r = await apiFetch(`${API}/roles/${selectedRole}`, { method: "DELETE" });
      if (!r.ok) throw new Error("Delete failed.");
      showFlash("Role deleted.");
      const remaining = roles.filter(r => r.key !== selectedRole);
      setSelectedRole(remaining.length ? remaining[0].key : null);
      setRoleDetail(null); fetchRolesList();
    } catch (err) { showFlash(err.message, true); }
    finally { setSavingRole(false); }
  }

  // ── Render ─────────────────────────────────────────────────────────

  if (!authChecked) {
    return (
      <main>
        <div className="login-container">
          <div className="login-card">
            <div className="login-loading">Loading...</div>
          </div>
        </div>
      </main>
    );
  }

  if (authRequired && !loggedIn) {
    return (
      <main>
        <div className="login-container">
          <div className="login-card">
            <div className="login-header">
              <h1>Email Resume</h1>
              <p>Enter password to continue</p>
            </div>
            <form onSubmit={handleLogin} className="login-form">
              <input
                type="password"
                placeholder="Password"
                value={loginPassword}
                onChange={e => setLoginPassword(e.target.value)}
                className="login-input"
                autoFocus
              />
              {loginError && <div className="login-error">{loginError}</div>}
              <button type="submit" className="btn-primary login-btn" disabled={loginLoading || !loginPassword}>
                {loginLoading ? "Logging in..." : "Login"}
              </button>
            </form>
          </div>
        </div>
      </main>
    );
  }

  return (
    <main>
      <div className="app-header">
        <h1>Email Resume</h1>
        <p>Send job-application emails with auto-generated resumes</p>
        {authRequired && (
          <button className="logout-btn" onClick={handleLogout}>Logout</button>
        )}
      </div>

      <div className="toast-container">
        {flash && (
          <div className={`toast ${flash.err ? "toast-error" : "toast-success"}`}>
            <span className="toast-icon">{flash.err ? "\u2718" : "\u2714"}</span>
            <span>{flash.msg}</span>
            <button className="toast-close" onClick={() => setFlash(null)}>&times;</button>
          </div>
        )}
      </div>

      <div className="tabs">
        <button className={`tab${tab === "send" ? " active" : ""}`} onClick={() => setTab("send")}>Send Email</button>
        <button className={`tab${tab === "resume" ? " active" : ""}`} onClick={() => setTab("resume")}>Resume Builder</button>
        <button className={`tab${tab === "settings" ? " active" : ""}`} onClick={() => { setTab("settings"); setSettingsForm({ ...profile }); }}>Settings</button>
        <button className={`tab${tab === "jd" ? " active" : ""}`} onClick={() => { setTab("jd"); if (aiConfigured === null) apiFetch(`${API}/ai-status`).then(r => r.json()).then(d => setAiConfigured(d)).catch(() => setAiConfigured({ configured: false })); }}>JD Resume</button>
      </div>

      {/* ══════════ SEND EMAIL ══════════ */}
      {tab === "send" && (
        <div className="card">
          <h2>Send Email</h2>
          <p className="subtitle">Fill in the recipient, pick a style, and send.</p>

          {profile.name && (
            <div className="profile-banner">
              <strong>{profile.name}</strong>
              <span>{[profile.email, profile.phone].filter(Boolean).join(" \u00b7 ")}</span>
            </div>
          )}

          <form onSubmit={sendDirect}>
            <div className="form-grid">
              <label>
                To Email *
                <div className="input-with-btn">
                  <input type="email" value={form.to_email} onChange={e => updateForm("to_email", e.target.value)} placeholder="hr@company.com" required />
                  <button type="button" className="btn-validate" onClick={() => validateEmail(form.to_email)} disabled={!form.to_email || validating}>
                    {validating ? <><span className="spinner" />Checking</> : "Verify"}
                  </button>
                </div>
              </label>

              {showCC || form.cc_emails ? (
                <label>
                  CC
                  <div className="input-with-btn">
                    <input type="text" value={form.cc_emails} onChange={e => updateForm("cc_emails", e.target.value)} placeholder="cc1@company.com, cc2@company.com" />
                    <button type="button" className="btn-cc-remove" onClick={() => { updateForm("cc_emails", ""); setShowCC(false); }}>Remove</button>
                  </div>
                </label>
              ) : (
                <label>
                  <span>&nbsp;</span>
                  <button type="button" className="btn-add-cc" onClick={() => setShowCC(true)}>+ Add CC</button>
                </label>
              )}

              <label>
                HR Name
                <input type="text" value={form.hr_name} onChange={e => updateForm("hr_name", e.target.value)} placeholder="Optional" />
              </label>

              <label>
                Company
                <input type="text" value={form.company_name} onChange={e => updateForm("company_name", e.target.value)} placeholder="Optional" />
              </label>
            </div>

            <div className="send-actions-top">
              <button type="submit" className="btn-send-direct" disabled={directSending || !form.to_email}>
                {directSending ? <><span className="spinner" />Sending...</> : "Send Email"}
              </button>
              <div className="resume-upload-inline">
                <label className="btn-upload-resume">
                  {uploadedResume ? "Change File" : "Upload Resume"}
                  <input type="file" accept=".pdf,.doc,.docx" onChange={e => { const file = e.target.files?.[0]; if (file) setUploadedResume(file); e.target.value = ""; }} style={{ display: "none" }} />
                </label>
                {uploadedResume ? (
                  <span className="resume-file-info">
                    {uploadedResume.name}
                    <button type="button" className="btn-remove-resume-sm" onClick={() => setUploadedResume(null)}>&times;</button>
                  </span>
                ) : (
                  <span className="resume-auto-hint">Auto-generated resume will be attached</span>
                )}
              </div>
            </div>

            <div className="form-grid">
              {hasDbRoles ? (
                <label>
                  Role *
                  <select value={form.role_key} onChange={e => updateForm("role_key", e.target.value)}>
                    <option value="">-- Select --</option>
                    {roles.map(r => <option key={r.key} value={r.key}>{r.title}</option>)}
                  </select>
                </label>
              ) : (
                <label>
                  Role *
                  <input type="text" value={form.role_title} onChange={e => updateForm("role_title", e.target.value)} placeholder="e.g. Software Engineer" />
                </label>
              )}

              <label>
                Experience
                <select value={form.experience_years} onChange={e => updateForm("experience_years", parseInt(e.target.value, 10))}>
                  {[1,2,3,4,5,6,7,8,9,10].map(n => <option key={n} value={n}>{n} {n === 1 ? "Year" : "Years"}</option>)}
                </select>
              </label>

              <label>
                Email Style
                <select value={templateStyle} onChange={e => changeTemplateStyle(e.target.value)}>
                  {templateStyles.map(s => <option key={s.key} value={s.key}>{s.label}</option>)}
                </select>
              </label>
            </div>

            {validation && (
              <div className={`validation-panel ${validation.valid ? "validation-ok" : "validation-fail"}`}>
                <div className="validation-header">
                  <strong>{validation.valid ? "\u2713 VALID" : "\u2717 INVALID"}: {validation.email}</strong>
                  <span className="validation-reason">{validation.reason}</span>
                </div>
                {validation.score !== undefined && (
                  <div className="validation-score">
                    <div className="score-bar-track">
                      <div className="score-bar-fill" style={{ width: `${validation.score}%`, background: validation.score >= 75 ? "#22c55e" : validation.score >= 50 ? "#f59e0b" : "#ef4444" }} />
                    </div>
                    <span className="score-text">{validation.score}/100 — {validation.score_label}</span>
                  </div>
                )}
                {validation.suggestion && (
                  <div className="validation-suggestion">
                    Did you mean <strong>{validation.suggestion}</strong>?
                    <button type="button" className="btn-use-suggestion" onClick={() => { updateForm("to_email", validation.suggestion); setValidation(null); }}>Use this</button>
                  </div>
                )}
                {validation.domain_info && (validation.domain_info.is_free_provider || validation.domain_info.has_spf || validation.domain_info.has_dmarc) && (
                  <div className="domain-info-tags">
                    {validation.domain_info.is_free_provider && <span className="domain-tag tag-info">Free Provider</span>}
                    {validation.domain_info.has_spf && <span className="domain-tag tag-pass">SPF</span>}
                    {validation.domain_info.has_dmarc && <span className="domain-tag tag-pass">DMARC</span>}
                    {validation.domain_info.is_catchall && <span className="domain-tag tag-warn">Catch-All</span>}
                  </div>
                )}
                <div className="validation-checks">
                  {(validation.checks || []).map((c, i) => (
                    <span key={i} className={`check-badge ${c.ok ? "check-pass" : "check-fail"}`} title={c.detail}>{c.ok ? "\u2713" : "\u2717"} {c.name.replace(/_/g, " ")}</span>
                  ))}
                </div>
              </div>
            )}

            <div className="message-section">
              <div className="message-section-header">
                <div>
                  <label style={{ marginBottom: 0 }}>Email Message</label>
                  <p className="subtitle" style={{ marginBottom: 0 }}>Auto-fills when you select a role and style.</p>
                </div>
              </div>
              {loadingPreview && <div className="template-loading"><span className="spinner" /> Loading template...</div>}
              <label>Subject <input type="text" value={form.custom_subject} onChange={e => updateForm("custom_subject", e.target.value)} placeholder="Subject auto-fills" /></label>
              <label>Body <textarea value={form.custom_body} onChange={e => updateForm("custom_body", e.target.value)} placeholder="Template auto-fills" rows={10} /></label>
            </div>
          </form>
        </div>
      )}

      {/* ══════════ RESUME BUILDER ══════════ */}
      {tab === "resume" && (
        <div className="resume-builder">
          <div className="role-sidebar">
            <div className="sidebar-header">
              <h3>Roles</h3>
              <button className="btn-primary btn-sm" onClick={() => setShowNewRole(true)}>+ New</button>
            </div>

            {showNewRole && (
              <div className="new-role-form">
                <input placeholder="key (e.g. sde_backend)" value={newRoleForm.key} onChange={e => setNewRoleForm(f => ({ ...f, key: e.target.value }))} />
                <input placeholder="Title" value={newRoleForm.title} onChange={e => setNewRoleForm(f => ({ ...f, title: e.target.value }))} />
                <div className="new-role-actions">
                  <button className="btn-primary btn-sm" onClick={createRole} disabled={savingRole}>Create</button>
                  <button className="btn-secondary btn-sm" onClick={() => { setShowNewRole(false); setNewRoleForm({ key: "", title: "" }); }}>Cancel</button>
                </div>
              </div>
            )}

            <div className="role-list">
              {allRoles.map(r => (
                <div key={r.key} className={`role-item${selectedRole === r.key ? " active" : ""}`} onClick={() => setSelectedRole(r.key)}>
                  <strong>{r.title}</strong>
                  <span className="role-item-key">{r.key}</span>
                </div>
              ))}
              {!allRoles.length && <p className="empty-state">No roles yet.</p>}
            </div>
          </div>

          <div className="role-editor">
            {roleDetail ? (
              <>
                <div className="editor-header">
                  <div>
                    <h2>{roleDetail.title}</h2>
                    <span className="role-key-badge">{selectedRole}</span>
                  </div>
                  <div className="editor-actions">
                    <button className="btn-delete btn-sm" onClick={deleteSelectedRole}>Delete Role</button>
                  </div>
                </div>

                <div className="download-section">
                  <div className="download-row">
                    <label className="download-label">
                      Experience
                      <select value={builderExpYears} onChange={e => setBuilderExpYears(parseInt(e.target.value, 10))} className="exp-select">
                        {[1,2,3,4,5,6,7,8,9,10].map(n => <option key={n} value={n}>{n} {n === 1 ? "Year" : "Years"}</option>)}
                      </select>
                    </label>
                    <div className="download-btns">
                      <button className="btn-primary" onClick={() => window.open(`${API}/resume/${selectedRole}/pdf?experience_years=${builderExpYears}`, "_blank")}>Preview PDF</button>
                      <button className="btn-send" onClick={() => { const a = document.createElement("a"); a.href = `${API}/resume/${selectedRole}/pdf?experience_years=${builderExpYears}`; a.download = `${selectedRole}_resume_${builderExpYears}yr.pdf`; document.body.appendChild(a); a.click(); document.body.removeChild(a); }}>Download PDF</button>
                      <button className="btn-secondary" onClick={() => { const a = document.createElement("a"); a.href = `${API}/resume/${selectedRole}/latex?experience_years=${builderExpYears}`; a.download = `${selectedRole}_resume_${builderExpYears}yr.tex`; document.body.appendChild(a); a.click(); document.body.removeChild(a); }}>Download LaTeX</button>
                    </div>
                  </div>
                </div>

                <div className="editor-section">
                  <h3>Basic Information</h3>
                  <div className="form-grid">
                    <label>Title <input value={roleDetail.title || ""} onChange={e => updateRoleField("title", e.target.value)} /></label>
                    <label>Previous Title <input value={roleDetail.previous_title || ""} onChange={e => updateRoleField("previous_title", e.target.value)} /></label>
                  </div>
                  <label>Summary <textarea rows={3} value={roleDetail.summary || ""} onChange={e => updateRoleField("summary", e.target.value)} /></label>
                  <label>Coursework <textarea rows={2} value={roleDetail.coursework || ""} onChange={e => updateRoleField("coursework", e.target.value)} /></label>
                  <div className="section-actions">
                    <button className="btn-primary btn-sm" onClick={saveBasicInfo} disabled={savingRole}>{savingRole && <span className="spinner" />}Save Basic Info</button>
                  </div>
                </div>

                <div className="editor-section">
                  <div className="section-header"><h3>Skills</h3><button className="btn-secondary btn-sm" onClick={addSkillCategory}>+ Category</button></div>
                  {(roleDetail.skills || []).map((cat, i) => (
                    <div key={i} className="skill-row">
                      <input className="skill-cat-input" value={cat.category} onChange={e => updateSkillCategory(i, "category", e.target.value)} placeholder="Category" />
                      <input className="skill-values-input" value={(cat.skills || []).join(", ")} onChange={e => updateSkillCategory(i, "skills", e.target.value.split(",").map(s => s.trim()).filter(Boolean))} placeholder="Skill1, Skill2, Skill3" />
                      <button className="btn-delete btn-xs" onClick={() => removeSkillCategory(i)}>X</button>
                    </div>
                  ))}
                  {!(roleDetail.skills || []).length && <p className="empty-state">No skill categories yet.</p>}
                  <div className="section-actions"><button className="btn-primary btn-sm" onClick={saveSkills} disabled={savingRole}>Save Skills</button></div>
                </div>

                <div className="editor-section">
                  <h3>Project Experience</h3>
                  {(roleDetail.clients || []).map((client, i) => (
                    <div key={i} className="experience-block">
                      <h4>{client.client_name} ({client.client_location}) &mdash; min {client.min_years}yr</h4>
                      <div className="bullet-list">
                        {(client.bullets || []).map((b, j) => (
                          <div key={j} className="bullet-item">
                            <span className="bullet-marker">&bull;</span>
                            <input value={b} onChange={e => updateClientBullet(i, j, e.target.value)} />
                            <button className="btn-delete btn-xs" onClick={() => removeClientBullet(i, j)}>X</button>
                          </div>
                        ))}
                        <button className="btn-add-bullet" onClick={() => addClientBullet(i)}>+ Bullet</button>
                      </div>
                    </div>
                  ))}
                  {!(roleDetail.clients || []).length && <p className="empty-state">No project entries.</p>}
                  <div className="section-actions"><button className="btn-primary btn-sm" onClick={saveClients} disabled={savingRole}>Save Projects</button></div>
                </div>

                {(roleDetail.achievements || []).length > 0 && (
                  <div className="editor-section">
                    <div className="section-header"><h3>Achievements</h3><button className="btn-secondary btn-sm" onClick={addAchievement}>+ Add</button></div>
                    <div className="bullet-list">
                      {roleDetail.achievements.map((a, i) => (
                        <div key={i} className="bullet-item">
                          <span className="bullet-marker">&bull;</span>
                          <input value={a} onChange={e => updateAchievement(i, e.target.value)} />
                          <button className="btn-delete btn-xs" onClick={() => removeAchievement(i)}>X</button>
                        </div>
                      ))}
                    </div>
                    <div className="section-actions"><button className="btn-primary btn-sm" onClick={saveAchievements} disabled={savingRole}>Save Achievements</button></div>
                  </div>
                )}

                <div className="editor-section">
                  <div className="section-header"><h3>Focus Areas</h3><button className="btn-secondary btn-sm" onClick={addFocusItem}>+ Add</button></div>
                  <div className="bullet-list">
                    {(roleDetail.focus || []).map((f, i) => (
                      <div key={i} className="bullet-item">
                        <span className="bullet-marker">&bull;</span>
                        <input value={f} onChange={e => updateFocusItem(i, e.target.value)} />
                        <button className="btn-delete btn-xs" onClick={() => removeFocusItem(i)}>X</button>
                      </div>
                    ))}
                  </div>
                  {!(roleDetail.focus || []).length && <p className="empty-state">No focus areas yet.</p>}
                  <div className="section-actions"><button className="btn-primary btn-sm" onClick={saveFocus} disabled={savingRole}>Save Focus Areas</button></div>
                </div>
              </>
            ) : (
              <div className="editor-empty">
                <p>{roles.length ? "Select a role from the sidebar." : "No roles available."}</p>
              </div>
            )}
          </div>
        </div>
      )}

      {/* ══════════ SETTINGS ══════════ */}
      {tab === "settings" && (
        <div className="settings-page">
          <div className="card">
            <h2>Email Defaults</h2>
            <p className="subtitle">Pre-filled when you compose an email. Saved in your browser.</p>
            <div className="form-grid">
              {hasDbRoles && (
                <label>
                  Default Role
                  <select value={form.role_key} onChange={e => { updateForm("role_key", e.target.value); setDefaultsChanged(true); }}>
                    <option value="">-- Select --</option>
                    {roles.map(r => <option key={r.key} value={r.key}>{r.title}</option>)}
                  </select>
                </label>
              )}
              <label>
                Experience Years
                <select value={form.experience_years} onChange={e => { updateForm("experience_years", parseInt(e.target.value, 10)); setDefaultsChanged(true); }}>
                  {[1,2,3,4,5,6,7,8,9,10].map(n => <option key={n} value={n}>{n} {n === 1 ? "Year" : "Years"}</option>)}
                </select>
              </label>
              <label>
                Email Style
                <select value={templateStyle} onChange={e => { changeTemplateStyle(e.target.value); setDefaultsChanged(true); }}>
                  {templateStyles.map(s => <option key={s.key} value={s.key}>{s.label}</option>)}
                </select>
              </label>
            </div>
            <div className="section-actions">
              <button className="btn-primary btn-sm" onClick={saveDefaults}>
                {defaultsChanged ? "Save Defaults" : "Saved"}
              </button>
            </div>
          </div>

          <div className="card">
            <h2>Personal Information</h2>
            <p className="subtitle">Used in email signatures and resume header.</p>
            <div className="form-grid">
              <label>Name <input value={settingsForm.name || ""} onChange={e => setSettingsForm(f => ({ ...f, name: e.target.value }))} /></label>
              <label>Email <input value={settingsForm.email || ""} onChange={e => setSettingsForm(f => ({ ...f, email: e.target.value }))} /></label>
              <label>Phone <input value={settingsForm.phone || ""} onChange={e => setSettingsForm(f => ({ ...f, phone: e.target.value }))} /></label>
              <label>Location <input value={settingsForm.location || ""} onChange={e => setSettingsForm(f => ({ ...f, location: e.target.value }))} /></label>
            </div>
          </div>

          <div className="card">
            <h2>Links</h2>
            <div className="form-grid">
              <label>LinkedIn <input value={settingsForm.linkedin || ""} onChange={e => setSettingsForm(f => ({ ...f, linkedin: e.target.value }))} placeholder="https://linkedin.com/in/..." /></label>
              <label>GitHub <input value={settingsForm.github || ""} onChange={e => setSettingsForm(f => ({ ...f, github: e.target.value }))} placeholder="https://github.com/..." /></label>
              <label>Portfolio <input value={settingsForm.portfolio || ""} onChange={e => setSettingsForm(f => ({ ...f, portfolio: e.target.value }))} placeholder="https://..." /></label>
            </div>
          </div>

          <div className="card">
            <h2>Company</h2>
            <p className="settings-section-label">Current Company</p>
            <div className="form-grid">
              <label>Company Name <input value={settingsForm.company_1_name || ""} onChange={e => setSettingsForm(f => ({ ...f, company_1_name: e.target.value }))} /></label>
              <label>Role <input value={settingsForm.company_1_role || ""} onChange={e => setSettingsForm(f => ({ ...f, company_1_role: e.target.value }))} /></label>
              <label>Location <input value={settingsForm.company_1_location || ""} onChange={e => setSettingsForm(f => ({ ...f, company_1_location: e.target.value }))} /></label>
              <label>Duration <input value={settingsForm.company_1_duration || ""} onChange={e => setSettingsForm(f => ({ ...f, company_1_duration: e.target.value }))} placeholder="e.g. Oct 2020 -- Present" /></label>
            </div>
            <p className="settings-section-label">Previous Company</p>
            <div className="form-grid">
              <label>Company Name <input value={settingsForm.company_2_name || ""} onChange={e => setSettingsForm(f => ({ ...f, company_2_name: e.target.value }))} /></label>
              <label>Role <input value={settingsForm.company_2_role || ""} onChange={e => setSettingsForm(f => ({ ...f, company_2_role: e.target.value }))} /></label>
              <label>Location <input value={settingsForm.company_2_location || ""} onChange={e => setSettingsForm(f => ({ ...f, company_2_location: e.target.value }))} /></label>
              <label>Duration <input value={settingsForm.company_2_duration || ""} onChange={e => setSettingsForm(f => ({ ...f, company_2_duration: e.target.value }))} /></label>
            </div>
          </div>

          <div className="card">
            <h2>Education</h2>
            <div className="form-grid">
              <label>Degree &amp; College <input value={settingsForm.education || ""} onChange={e => setSettingsForm(f => ({ ...f, education: e.target.value }))} placeholder="B.Tech, XYZ College" /></label>
              <label>Graduation Year <input value={settingsForm.graduation_year || ""} onChange={e => setSettingsForm(f => ({ ...f, graduation_year: e.target.value }))} placeholder="2020 -- 2024" /></label>
              <label>Total Experience <input value={settingsForm.experience_years || ""} onChange={e => setSettingsForm(f => ({ ...f, experience_years: e.target.value }))} placeholder="e.g. 4+" /></label>
            </div>
          </div>

          <div className="actions" style={{ marginBottom: 40 }}>
            <button className="btn-primary" onClick={saveSettings} disabled={savingSettings}>
              {savingSettings ? <><span className="spinner" />Saving...</> : "Save All Settings"}
            </button>
          </div>
        </div>
      )}

      {/* ══════════ JD RESUME ══════════ */}
      {tab === "jd" && (
        <div className="card jd-resume-card">
          <h2>AI Resume from Job Description</h2>
          <p className="subtitle">Paste a job description and generate an ATS-tailored resume instantly.</p>

          {aiConfigured && !aiConfigured.configured && (
            <div className="flash flash-error" style={{ marginBottom: 16 }}>
              No AI API key configured. Set <code>ANTHROPIC_API_KEY</code> or <code>OPENAI_API_KEY</code> in your backend <code>.env</code> file.
            </div>
          )}

          <div className="jd-input-section">
            <label className="jd-label">
              Job Description
              <textarea
                className="jd-textarea"
                value={jdText}
                onChange={e => setJdText(e.target.value)}
                placeholder="Paste the full job description here..."
                rows={12}
              />
            </label>
            <div className="jd-controls">
              <label className="jd-exp-label">
                Experience (years)
                <input type="number" min={0} max={30} value={jdExpYears} onChange={e => setJdExpYears(parseInt(e.target.value, 10) || 0)} className="jd-exp-input" />
              </label>
              <button
                className="btn-primary jd-generate-btn"
                disabled={jdGenerating || !jdText.trim() || (aiConfigured && !aiConfigured.configured)}
                onClick={async () => {
                  setJdGenerating(true);
                  setJdError(null);
                  setJdResult(null);
                  try {
                    const res = await apiFetch(`${API}/generate-jd-resume`, {
                      method: "POST",
                      headers: { "Content-Type": "application/json" },
                      body: JSON.stringify({ job_description: jdText, experience_years: jdExpYears }),
                    });
                    if (!res.ok) {
                      const err = await res.json().catch(() => ({}));
                      throw new Error(err.detail || `Error ${res.status}`);
                    }
                    const data = await res.json();
                    setJdResult(data);
                  } catch (e) {
                    setJdError(e.message);
                  } finally {
                    setJdGenerating(false);
                  }
                }}
              >
                {jdGenerating ? <><span className="spinner" />Generating...</> : "Generate Resume"}
              </button>
            </div>
          </div>

          {jdError && <div className="flash flash-error">{jdError}</div>}

          {jdResult && (
            <div className="jd-result">
              <div className="jd-result-header">
                <div>
                  <h3>{jdResult.matched_title || "Generated Resume"}</h3>
                  {jdResult.match_score != null && (
                    <span className={`jd-score ${jdResult.match_score >= 80 ? "high" : jdResult.match_score >= 60 ? "mid" : "low"}`}>
                      {jdResult.match_score}% Match
                    </span>
                  )}
                </div>
                <button
                  className="btn-primary"
                  onClick={async () => {
                    try {
                      const res = await apiFetch(`${API}/generate-jd-resume/pdf`, {
                        method: "POST",
                        headers: { "Content-Type": "application/json" },
                        body: JSON.stringify(jdResult),
                      });
                      if (!res.ok) throw new Error("PDF generation failed");
                      const blob = await res.blob();
                      const url = URL.createObjectURL(blob);
                      const a = document.createElement("a");
                      a.href = url;
                      a.download = `resume_${(jdResult.matched_title || "tailored").replace(/\s+/g, "_")}.pdf`;
                      a.click();
                      URL.revokeObjectURL(url);
                    } catch (e) {
                      showFlash(e.message, true);
                    }
                  }}
                >
                  Download PDF (100% ATS)
                </button>
              </div>

              {jdResult.keywords_matched && jdResult.keywords_matched.length > 0 && (
                <div className="jd-keywords">
                  <h4>Keywords Matched</h4>
                  <div className="jd-tags">
                    {jdResult.keywords_matched.map((kw, i) => <span key={i} className="jd-tag matched">{kw}</span>)}
                  </div>
                </div>
              )}
              {jdResult.keywords_missing && jdResult.keywords_missing.length > 0 && (
                <div className="jd-keywords">
                  <h4>Keywords Missing</h4>
                  <div className="jd-tags">
                    {jdResult.keywords_missing.map((kw, i) => <span key={i} className="jd-tag missing">{kw}</span>)}
                  </div>
                </div>
              )}

              {jdResult.summary && (
                <div className="jd-section">
                  <h4>Professional Summary</h4>
                  <p>{jdResult.summary}</p>
                </div>
              )}

              {jdResult.skills && jdResult.skills.length > 0 && (
                <div className="jd-section">
                  <h4>Technical Skills</h4>
                  {jdResult.skills.map((s, i) => (
                    <div key={i} style={{ marginBottom: 6 }}>
                      <strong style={{ fontSize: 13, color: "var(--text-secondary)" }}>{typeof s === "string" ? s : s.category}: </strong>
                      <span>{Array.isArray(s.skills) ? s.skills.join(", ") : String(s)}</span>
                    </div>
                  ))}
                </div>
              )}

              {jdResult.experience && jdResult.experience.length > 0 && (
                <div className="jd-section">
                  <h4>Experience</h4>
                  {jdResult.experience.map((exp, i) => (
                    <div key={i} className="jd-exp-item">
                      <strong>{exp.title || exp.role}</strong>{exp.company ? ` at ${exp.company}` : ""}
                      {exp.bullets && <ul>{exp.bullets.map((b, j) => <li key={j}>{b}</li>)}</ul>}
                    </div>
                  ))}
                </div>
              )}

              {jdResult.projects && jdResult.projects.length > 0 && (
                <div className="jd-section">
                  <h4>Projects</h4>
                  {jdResult.projects.map((proj, i) => (
                    <div key={i} className="jd-exp-item">
                      <strong>{proj.name || proj.title}</strong>
                      {proj.description && <p>{proj.description}</p>}
                      {proj.bullets && <ul>{proj.bullets.map((b, j) => <li key={j}>{b}</li>)}</ul>}
                    </div>
                  ))}
                </div>
              )}

              {jdResult.achievements && jdResult.achievements.length > 0 && (
                <div className="jd-section">
                  <h4>Key Achievements</h4>
                  <ul>{jdResult.achievements.map((a, i) => <li key={i}>{a}</li>)}</ul>
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </main>
  );
}
