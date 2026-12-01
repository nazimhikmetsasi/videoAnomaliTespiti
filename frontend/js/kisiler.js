// Kisiler ekrani (ASAMA15_PLAN.md SS4.5). GET /api/persons operator+, ekleme/
// silme yalniz admin. Fotograf sunucuda bellekte islenir, yalniz yuz gomlemesi
// saklanir. app.js: requireAuth/api/fmtDateTime/FORBIDDEN_MSG/_escXml.

requireAuth();

const _tbody = document.querySelector("table tbody");
const _form = document.getElementById("personForm");
const _consent = document.getElementById("personConsent");
const _submit = document.getElementById("personSubmit");
const _err = document.getElementById("personError");

// Riza kutusu isaretlenmeden gonder dugmesi pasif.
_consent.addEventListener("change", () => { _submit.disabled = !_consent.checked; });

function _msgRow(text) {
    const tr = document.createElement("tr");
    tr.innerHTML = `<td colspan="4" class="py-8 px-4 text-center text-on-surface-variant">${_escXml(text)}</td>`;
    return tr;
}

function _showError(text) {
    _err.textContent = text || "";
    _err.hidden = !text;
}

async function _delete(person) {
    if (!confirm('"' + person.name + '" kaydı ve yüz gömmeleri silinsin mi?')) return;
    try {
        await api("/api/persons/" + person.id, { method: "DELETE" });
        load();
    } catch (e) {
        alert(e.message === FORBIDDEN_MSG ? "bu işlem için yetkiniz yok" : e.message);
    }
}

function _fill(persons) {
    _tbody.innerHTML = "";
    if (persons.length === 0) {
        _tbody.appendChild(_msgRow("kayıtlı kişi yok"));
        return;
    }
    for (const p of persons) {
        const tr = document.createElement("tr");
        tr.className = "hover:bg-surface-container-highest transition-colors";
        // Kullanici verisi (ad) yalnizca textContent ile basilir.
        const name = document.createElement("td");
        name.className = "py-2 px-4 text-on-surface font-medium";
        name.textContent = p.name;
        const count = document.createElement("td");
        count.className = "py-2 px-4 font-data-mono text-data-mono text-on-surface-variant";
        count.textContent = String(p.embedding_count);
        const date = document.createElement("td");
        date.className = "py-2 px-4 font-data-mono text-data-mono text-on-surface-variant";
        date.textContent = fmtDateTime(p.created_at);
        const actions = document.createElement("td");
        actions.className = "py-2 px-4 text-right";
        const del = document.createElement("button");
        del.className = "text-on-surface-variant hover:text-error transition-colors p-1";
        del.title = "Sil";
        del.innerHTML = '<span class="material-symbols-outlined text-sm" data-icon="delete">delete</span>';
        del.addEventListener("click", () => _delete(p));
        actions.appendChild(del);
        tr.append(name, count, date, actions);
        _tbody.appendChild(tr);
    }
}

async function load() {
    try {
        _fill(await api("/api/persons"));
    } catch (e) {
        _tbody.innerHTML = "";
        _tbody.appendChild(_msgRow(e.message === FORBIDDEN_MSG ? "bu ekran için yetkiniz yok"
                                                              : "kişi listesi alınamadı: " + e.message));
    }
}

_form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!_consent.checked) return;
    _showError("");
    const files = document.getElementById("personPhotos").files;
    if (files.length < 1 || files.length > 5) { _showError("1-5 fotoğraf seçin."); return; }
    const fd = new FormData();
    fd.append("name", document.getElementById("personName").value.trim());
    fd.append("consent", "true");
    for (const f of files) fd.append("photos", f);
    _submit.disabled = true;
    try {
        // FormData: api() govdeyi JSON'a cevirmez (nesne degil), Content-Type'i tarayici koyar.
        await api("/api/persons", { method: "POST", body: fd });
        _form.reset();
        load();
    } catch (err) {
        _showError(err.message === FORBIDDEN_MSG ? "bu işlem için yetkiniz yok" : err.message);
    } finally {
        _submit.disabled = !_consent.checked;
    }
});

document.addEventListener("DOMContentLoaded", load);
