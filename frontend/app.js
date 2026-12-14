// 后端 API 基础地址
const API_BASE = "http://127.0.0.1:8001";

// ========== Tab 切换 ==========
document.querySelectorAll(".tab").forEach((tab) => {
    tab.addEventListener("click", () => {
        document.querySelectorAll(".tab").forEach((t) => t.classList.remove("active"));
        document.querySelectorAll(".panel-item").forEach((p) => p.classList.remove("active"));
        tab.classList.add("active");
        document.getElementById("panel-" + tab.dataset.tab).classList.add("active");
        // 切到库/历史 tab 时自动加载数据
        const name = tab.dataset.tab;
        if (name === "resumes") loadResumes();
        if (name === "jobs") loadJobs();
        if (name === "history") loadHistory();
        if (name === "dashboard") loadStats();
        if (name === "market") { searchJobs(); loadFavoriteIds(); }
        if (name === "chat") initChat();
        if (name === "pipeline") { loadResumeSelect("pipe-resume-select"); loadJobSelect("pipe-job-select"); }
        if (name === "recommend") loadResumeSelect("rec-resume-select");
        if (name === "report") { loadResumeSelect("report-resume-select"); loadJobSelect("report-job-select"); }
        if (name === "talent") loadJobSelect("talent-job-select");
        if (name === "interview") loadJobSelect("iv-job-select");
        if (name === "ner") loadResumeSelect("ner-resume-select");
        if (name === "keyword") { loadResumeSelect("kw-resume-select"); loadJobSelect("kw-job-select"); }
        if (name === "match") { loadResumeSelect("match-resume-select"); loadJobSelect("match-job-select"); }
        if (name === "advice") { loadResumeSelect("advice-resume-select"); loadJobSelect("advice-job-select"); }
        if (name === "classify") loadResumeSelect("cls-resume-select");
    });
});

// ========== 通用请求 ==========
async function post(url, body) {
    const resp = await fetch(API_BASE + url, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
    });
    if (!resp.ok) {
        const err = await resp.text();
        throw new Error(`请求失败(${resp.status})：${err}`);
    }
    return resp.json();
}

async function get(url) {
    const resp = await fetch(API_BASE + url);
    if (!resp.ok) {
        const err = await resp.text();
        throw new Error(`请求失败(${resp.status})：${err}`);
    }
    return resp.json();
}

async function del(url) {
    const resp = await fetch(API_BASE + url, { method: "DELETE" });
    if (!resp.ok) {
        const err = await resp.text();
        throw new Error(`请求失败(${resp.status})：${err}`);
    }
    return resp.json();
}

// 显示错误
function showError(el, msg) {
    el.className = "result error";
    el.textContent = "⚠ " + msg;
}
function showResult(el, html) {
    el.className = "result";
    el.innerHTML = html;
}
// 转义 HTML，防止文本内容注入破坏页面
function esc(s) {
    return String(s).replace(/[&<>"']/g, (c) => ({
        "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    }[c]));
}

// ========== 可视化：匹配分仪表盘 ==========
function drawGauge(canvasId, score) {
    const canvas = document.getElementById(canvasId);
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    const w = canvas.width, h = canvas.height;
    const cx = w / 2, cy = h * 0.78, r = Math.min(w, h) * 0.42;
    ctx.clearRect(0, 0, w, h);

    const startAngle = Math.PI, endAngle = 2 * Math.PI;
    // 底色弧
    ctx.lineWidth = 18;
    ctx.lineCap = "round";
    ctx.strokeStyle = "#e8e8e8";
    ctx.beginPath();
    ctx.arc(cx, cy, r, startAngle, endAngle);
    ctx.stroke();
    // 分数弧
    const frac = Math.max(0, Math.min(100, score)) / 100;
    const color = score >= 70 ? "#2ecc71" : (score >= 40 ? "#f39c12" : "#e74c3c");
    ctx.strokeStyle = color;
    ctx.beginPath();
    ctx.arc(cx, cy, r, startAngle, startAngle + Math.PI * frac);
    ctx.stroke();
    // 分数文字
    ctx.fillStyle = "#333";
    ctx.font = "bold 34px sans-serif";
    ctx.textAlign = "center";
    ctx.fillText(Math.round(score), cx, cy - 8);
    ctx.font = "13px sans-serif";
    ctx.fillStyle = "#999";
    ctx.fillText("匹配分", cx, cy + 18);
}

// ========== 可视化：技能覆盖雷达图 ==========
function drawRadar(canvasId, labels, values) {
    const canvas = document.getElementById(canvasId);
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    const w = canvas.width, h = canvas.height;
    const cx = w / 2, cy = h / 2;
    const N = Math.max(3, labels.length);
    const R = Math.min(w, h) * 0.36;
    ctx.clearRect(0, 0, w, h);

    // 同心网格
    for (let ring = 1; ring <= 4; ring++) {
        const rr = R * ring / 4;
        ctx.beginPath();
        for (let i = 0; i <= N; i++) {
            const ang = -Math.PI / 2 + i * 2 * Math.PI / N;
            const x = cx + rr * Math.cos(ang), y = cy + rr * Math.sin(ang);
            i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
        }
        ctx.strokeStyle = "#e0e0e0";
        ctx.stroke();
    }
    // 轴线
    for (let i = 0; i < N; i++) {
        const ang = -Math.PI / 2 + i * 2 * Math.PI / N;
        ctx.beginPath();
        ctx.moveTo(cx, cy);
        ctx.lineTo(cx + R * Math.cos(ang), cy + R * Math.sin(ang));
        ctx.strokeStyle = "#e0e0e0";
        ctx.stroke();
    }
    // 数据多边形
    ctx.beginPath();
    for (let i = 0; i <= N; i++) {
        const idx = i % N;
        const v = Math.max(0, Math.min(1, values[idx] || 0));
        const rr = R * v;
        const ang = -Math.PI / 2 + idx * 2 * Math.PI / N;
        const x = cx + rr * Math.cos(ang), y = cy + rr * Math.sin(ang);
        i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
    }
    ctx.closePath();
    ctx.fillStyle = "rgba(58, 123, 213, 0.25)";
    ctx.fill();
    ctx.strokeStyle = "#3a7bd5";
    ctx.lineWidth = 2;
    ctx.stroke();

    // 标签
    ctx.fillStyle = "#333";
    ctx.font = "12px sans-serif";
    ctx.textAlign = "center";
    for (let i = 0; i < N; i++) {
        const ang = -Math.PI / 2 + i * 2 * Math.PI / N;
        const x = cx + (R + 22) * Math.cos(ang), y = cy + (R + 22) * Math.sin(ang);
        ctx.fillText(labels[i] || "", x, y);
    }
}

// ========== 一键全流程 ==========
async function runPipeline() {
    const resume = document.getElementById("pipe-resume").value.trim();
    const job = document.getElementById("pipe-job").value.trim();
    const resultEl = document.getElementById("pipeline-result");
    if (!resume || !job) { showError(resultEl, "请同时填写简历和岗位描述"); return; }

    const btn = document.getElementById("pipe-btn");
    btn.disabled = true;
    resultEl.className = "pipeline";
    resultEl.innerHTML = `<div class="pipe-step loading">🔄 正在执行全流程，请稍候（首次调用需加载向量模型，可能较慢）...</div>`;

    try {
        const data = await post("/pipeline/run", { resume_text: resume, job_text: job, top_k: 10 });

        const entities = data.ner.entities.map((e) =>
            `<span class="tag entity">${e.label}：${e.value}</span>`
        ).join("") || "未抽取到实体";

        const keywords = data.keywords.keywords.map((k) =>
            `<span class="tag skill">${k.word}</span>`
        ).join("") || "无";

        const matched = data.match.matched_skills.map((s) =>
            `<span class="tag matched">${s.job_skill}←${s.resume_skill}</span>`
        ).join("") || "无";
        const missing = data.match.missing_skills.map((s) =>
            `<span class="tag missing">${s}</span>`
        ).join("") || "无";

        const advice = data.advice.advice.map((a) => `<li>${a}</li>`).join("") || "<li>无</li>";

        resultEl.innerHTML = `
            <div class="pipe-step done">
                <div class="pipe-title">① 简历实体抽取（NER）</div>
                <div class="pipe-body">${entities}</div>
            </div>
            <div class="pipe-step done">
                <div class="pipe-title">② 技能关键词提取</div>
                <div class="pipe-body">${keywords}</div>
            </div>
            <div class="pipe-step done">
                <div class="pipe-title">③ 简历—岗位语义匹配</div>
                <div class="pipe-body">
                    <div class="rec-overview">
                        <div class="rec-gauge"><canvas id="gauge-canvas" width="200" height="130"></canvas></div>
                        <div class="gauge-detail">
                            <div>语义相似度：<strong>${data.match.semantic_similarity}</strong></div>
                            <div style="margin-top:6px">技能覆盖率：<strong>${data.match.skill_coverage}</strong></div>
                        </div>
                    </div>
                    <div style="margin-top:10px"><strong>匹配技能：</strong>${matched}</div>
                    <div style="margin-top:8px"><strong>缺失技能：</strong>${missing}</div>
                </div>
            </div>
            <div class="pipe-step done">
                <div class="pipe-title">④ 简历优化建议生成（${data.advice.method === "llm" ? "大模型生成" : "规则模板"}）</div>
                <div class="pipe-body"><ul style="padding-left:20px">${advice}</ul></div>
            </div>
        `;
        drawGauge("gauge-canvas", data.match.score);
    } catch (e) {
        showError(resultEl, e.message);
    } finally {
        btn.disabled = false;
    }
}

// ========== 岗位智能推荐 ==========
async function runRecommend() {
    const resume = document.getElementById("rec-resume").value.trim();
    const topk = document.getElementById("rec-topk").value;
    const resultEl = document.getElementById("rec-result");
    if (!resume) { showError(resultEl, "请输入简历文本"); return; }

    const btn = document.getElementById("rec-btn");
    btn.disabled = true;
    resultEl.className = "result";
    resultEl.innerHTML = `<div class="pipe-step loading">🔄 正在匹配岗位库内所有岗位...</div>`;

    try {
        const data = await post("/recommend", { resume_text: resume, top_k: parseInt(topk) || 5 });
        if (!data.recommendations.length) {
            showResult(resultEl, "岗位库为空，请先在「岗位库」tab 添加岗位。");
            return;
        }
        const top = data.recommendations[0];

        // 构造雷达图数据（技能维度 = 岗位要求技能，值 = 简历覆盖相似度）
        const labels = [], values = [];
        top.matched_skills.forEach((s) => { labels.push(s.job_skill); values.push(Math.max(0.15, s.similarity)); });
        top.missing_skills.forEach((s) => { if (labels.length < 6) { labels.push(s); values.push(0.02); } });
        const radarLabels = labels.slice(0, 6);
        const radarValues = values.slice(0, 6);

        // 推荐列表
        const list = data.recommendations.map((r, i) => `
            <div class="rec-item ${i === 0 ? "rec-top" : ""}">
                <div class="rec-rank">${i + 1}</div>
                <div class="rec-info">
                    <div class="rec-title">${esc(r.job_title)}</div>
                    <div class="rec-bar"><div class="rec-bar-fill" style="width:${r.score}%"></div></div>
                </div>
                <div class="rec-score">${r.score}</div>
                <div class="rec-tags">
                    <span class="rec-hit">命中 ${r.matched_skills.length}</span>
                    <span class="rec-miss">缺失 ${r.missing_skills.length}</span>
                </div>
            </div>
        `).join("");

        resultEl.innerHTML = `
            <div class="rec-overview">
                <div class="rec-gauge">
                    <div class="rec-gauge-label">最佳匹配</div>
                    <canvas id="gauge-canvas" width="220" height="150"></canvas>
                </div>
                <div class="rec-radar">
                    <div class="rec-gauge-label">技能覆盖雷达图（${top.job_title}）</div>
                    <canvas id="radar-canvas" width="270" height="240"></canvas>
                </div>
            </div>
            <div class="rec-summary">
                共 <strong>${data.total_jobs}</strong> 个岗位 · 召回方式：<strong>${data.recall_method}</strong> · 最佳匹配 <strong>${esc(top.job_title)}</strong>（${top.score} 分）
            </div>
            <div class="rec-list">${list}</div>
        `;
        drawGauge("gauge-canvas", top.score);
        drawRadar("radar-canvas", radarLabels, radarValues);
    } catch (e) {
        showError(resultEl, e.message);
    } finally {
        btn.disabled = false;
    }
}

// ========== 简历库管理 ==========
async function loadResumes() {
    const el = document.getElementById("resumes-list");
    try {
        const rows = await get("/resumes");
        if (!rows.length) {
            showResult(el, "简历库为空，上传或粘贴一份简历试试。");
            return;
        }
        const html = rows.map((r) => `
            <div class="lib-item">
                <div class="lib-info">
                    <div class="lib-title">${esc(r.title)} <span class="lib-id">#${r.id}</span></div>
                    <div class="lib-preview">${esc(r.preview)}...</div>
                    <div class="lib-time">${r.created_at}</div>
                </div>
                <div class="lib-actions">
                    <button class="btn btn-sm" onclick="useResume(${r.id})">用于推荐</button>
                    <button class="btn btn-sm btn-danger" onclick="deleteResume(${r.id})">删除</button>
                </div>
            </div>
        `).join("");
        showResult(el, html);
    } catch (e) {
        showError(el, e.message);
    }
}

async function uploadResume() {
    const fileInput = document.getElementById("resume-file");
    const file = fileInput.files[0];
    const el = document.getElementById("resumes-list");
    if (!file) { showError(el, "请先选择文件"); return; }
    const fd = new FormData();
    fd.append("file", file);
    try {
        const resp = await fetch(API_BASE + "/resumes/upload", { method: "POST", body: fd });
        if (!resp.ok) throw new Error(await resp.text());
        fileInput.value = "";
        await loadResumes();
    } catch (e) {
        showError(el, e.message);
    }
}

async function createResume() {
    const text = document.getElementById("resume-text").value.trim();
    const el = document.getElementById("resumes-list");
    if (!text) { showError(el, "请先粘贴简历文本"); return; }
    try {
        await post("/resumes", { text });
        document.getElementById("resume-text").value = "";
        await loadResumes();
    } catch (e) {
        showError(el, e.message);
    }
}

async function deleteResume(id) {
    if (!confirm("确定删除这份简历吗？")) return;
    const el = document.getElementById("resumes-list");
    try {
        await del("/resumes/" + id);
        await loadResumes();
    } catch (e) {
        showError(el, e.message);
    }
}

// 从简历库加载一份简历到推荐框
async function useResume(id) {
    try {
        const r = await get("/resumes/" + id);
        document.getElementById("rec-resume").value = r.raw_text;
        // 切到推荐 tab
        document.querySelectorAll(".tab").forEach((t) => t.classList.remove("active"));
        document.querySelectorAll(".panel-item").forEach((p) => p.classList.remove("active"));
        document.querySelector('[data-tab="recommend"]').classList.add("active");
        document.getElementById("panel-recommend").classList.add("active");
    } catch (e) {
        alert(e.message);
    }
}

// ========== 岗位库管理 ==========
async function loadJobs() {
    const el = document.getElementById("jobs-list");
    try {
        const rows = await get("/jobs");
        if (!rows.length) {
            showResult(el, "岗位库为空，添加几个岗位后「岗位推荐」功能才能用。");
            return;
        }
        const html = rows.map((j) => `
            <div class="lib-item">
                <div class="lib-info">
                    <div class="lib-title">${esc(j.title)} <span class="lib-id">#${j.id}</span></div>
                    <div class="lib-meta">${esc(j.company || "")}${j.city ? " · " + esc(j.city) : ""}${j.salary_min ? " · " + j.salary_min + "-" + j.salary_max + "K" : ""}${j.experience ? " · " + esc(j.experience) : ""}</div>
                    <div class="lib-preview">${esc((j.jd_text || "").slice(0, 50))}...</div>
                    <div class="lib-time">${j.created_at}</div>
                </div>
                <div class="lib-actions">
                    <button class="btn btn-sm btn-danger" onclick="deleteJob(${j.id})">删除</button>
                </div>
            </div>
        `).join("");
        showResult(el, html);
    } catch (e) {
        showError(el, e.message);
    }
}

async function uploadJob() {
    const fileInput = document.getElementById("job-file");
    const file = fileInput.files[0];
    const el = document.getElementById("jobs-list");
    if (!file) { showError(el, "请先选择文件"); return; }
    const fd = new FormData();
    fd.append("file", file);
    try {
        const resp = await fetch(API_BASE + "/jobs/upload", { method: "POST", body: fd });
        if (!resp.ok) throw new Error(await resp.text());
        fileInput.value = "";
        await loadJobs();
    } catch (e) {
        showError(el, e.message);
    }
}

async function createJob() {
    const title = document.getElementById("job-title").value.trim();
    const text = document.getElementById("job-text").value.trim();
    const el = document.getElementById("jobs-list");
    if (!title || !text) { showError(el, "请填写岗位名称和岗位描述"); return; }
    const body = {
        title,
        jd_text: text,
        company: document.getElementById("job-company").value.trim() || null,
        salary_min: document.getElementById("job-salary-min").value ? parseInt(document.getElementById("job-salary-min").value) : null,
        salary_max: document.getElementById("job-salary-max").value ? parseInt(document.getElementById("job-salary-max").value) : null,
        city: document.getElementById("job-city").value || null,
        experience: document.getElementById("job-experience").value || null,
        education: document.getElementById("job-education").value || null,
        industry: document.getElementById("job-industry").value || null,
        benefits: document.getElementById("job-benefits").value.trim()
            ? document.getElementById("job-benefits").value.split(/[,，]/).map((s) => s.trim()).filter(Boolean)
            : null,
    };
    try {
        await post("/jobs", body);
        document.getElementById("job-title").value = "";
        document.getElementById("job-company").value = "";
        document.getElementById("job-salary-min").value = "";
        document.getElementById("job-salary-max").value = "";
        document.getElementById("job-city").value = "";
        document.getElementById("job-experience").value = "";
        document.getElementById("job-education").value = "";
        document.getElementById("job-industry").value = "";
        document.getElementById("job-benefits").value = "";
        document.getElementById("job-text").value = "";
        await loadJobs();
    } catch (e) {
        showError(el, e.message);
    }
}

async function deleteJob(id) {
    if (!confirm("确定删除这个岗位吗？")) return;
    const el = document.getElementById("jobs-list");
    try {
        await del("/jobs/" + id);
        await loadJobs();
    } catch (e) {
        showError(el, e.message);
    }
}

// ========== 匹配历史 ==========
async function loadHistory() {
    const el = document.getElementById("history-list");
    try {
        const rows = await get("/history");
        if (!rows.length) {
            showResult(el, "暂无匹配记录，去「岗位智能推荐」跑一次就有啦。");
            return;
        }
        const html = rows.map((h) => `
            <div class="lib-item">
                <div class="lib-info">
                    <div class="lib-title">${esc(h.resume_title)} → ${esc(h.job_title)}</div>
                    <div class="lib-preview">综合匹配分：<strong class="hist-score">${h.score}</strong></div>
                    <div class="lib-time">${h.created_at}</div>
                </div>
                <div class="lib-actions">
                    <button class="btn btn-sm" onclick="viewHistory(${h.id})">查看详情</button>
                    <button class="btn btn-sm btn-danger" onclick="deleteHistory(${h.id})">删除</button>
                </div>
            </div>
        `).join("");
        showResult(el, html);
    } catch (e) {
        showError(el, e.message);
    }
}

async function viewHistory(id) {
    try {
        const h = await get("/history/" + id);
        const recs = (h.gap || []).map((r, i) => `
            <div class="rec-item ${i === 0 ? "rec-top" : ""}">
                <div class="rec-rank">${i + 1}</div>
                <div class="rec-info">
                    <div class="rec-title">${esc(r.job_title)}</div>
                    <div class="rec-bar"><div class="rec-bar-fill" style="width:${r.score}%"></div></div>
                </div>
                <div class="rec-score">${r.score}</div>
            </div>
        `).join("");
        const detailHtml = `
            <div class="history-detail">
                <div class="history-detail-head">历史记录 #${h.id} · ${h.created_at} · 最高分 ${h.score}</div>
                ${recs}
                <div style="margin-top:12px"><button class="btn btn-ghost" onclick="loadHistory()">← 返回列表</button></div>
            </div>
        `;
        const el = document.getElementById("history-list");
        el.className = "result";
        el.innerHTML = detailHtml;
    } catch (e) {
        alert(e.message);
    }
}

async function deleteHistory(id) {
    if (!confirm("确定删除这条记录吗？")) return;
    const el = document.getElementById("history-list");
    try {
        await del("/history/" + id);
        await loadHistory();
    } catch (e) {
        showError(el, e.message);
    }
}

// ========== 功能1：实体抽取 ==========
async function runNer() {
    const input = document.getElementById("ner-input").value.trim();
    const resultEl = document.getElementById("ner-result");
    if (!input) { showError(resultEl, "请输入简历文本"); return; }

    const btn = event.target;
    btn.disabled = true;
    try {
        const data = await post("/ner/extract", { text: input });
        if (!data.entities.length) {
            showResult(resultEl, "未抽取到实体，请检查输入内容。");
        } else {
            const html = data.entities.map((e) =>
                `<span class="tag entity">${e.label}：${e.value}</span>`
            ).join("");
            showResult(resultEl, `<div><strong>抽取结果（${data.entities.length} 个）：</strong></div><div style="margin-top:8px">${html}</div>`);
        }
    } catch (e) {
        showError(resultEl, e.message);
    } finally {
        btn.disabled = false;
    }
}

// ========== 功能2：关键词提取 ==========
async function runKeyword() {
    const input = document.getElementById("kw-input").value.trim();
    const topk = document.getElementById("kw-topk").value;
    const resultEl = document.getElementById("kw-result");
    if (!input) { showError(resultEl, "请输入文本"); return; }

    const btn = event.target;
    btn.disabled = true;
    try {
        const data = await post(`/keyword/extract?top_k=${topk}`, { text: input });
        if (!data.keywords.length) {
            showResult(resultEl, "未提取到关键词。");
        } else {
            const html = data.keywords.map((k) =>
                `<span class="tag skill">${k.word}（${k.weight}）</span>`
            ).join("");
            showResult(resultEl, `<div><strong>关键词（共 ${data.keywords.length} 个）：</strong></div><div style="margin-top:8px">${html}</div>`);
        }
    } catch (e) {
        showError(resultEl, e.message);
    } finally {
        btn.disabled = false;
    }
}

// ========== 功能3：语义匹配 ==========
async function runMatch() {
    const resume = document.getElementById("match-resume").value.trim();
    const job = document.getElementById("match-job").value.trim();
    const resultEl = document.getElementById("match-result");
    if (!resume || !job) { showError(resultEl, "请同时填写简历和岗位描述"); return; }

    const btn = event.target;
    btn.disabled = true;
    try {
        const data = await post("/match/score", { resume_text: resume, job_text: job });
        const matched = data.matched_skills.map((s) =>
            `<span class="tag matched">${s.job_skill}←${s.resume_skill}(${s.similarity})</span>`
        ).join("") || "无";
        const missing = data.missing_skills.map((s) => `<span class="tag missing">${s}</span>`).join("") || "无";
        showResult(resultEl, `
            <div class="rec-overview">
                <div class="rec-gauge"><canvas id="gauge-canvas" width="200" height="130"></canvas></div>
                <div class="gauge-detail">
                    <div>语义相似度：<strong>${data.semantic_similarity}</strong></div>
                    <div style="margin-top:6px">技能覆盖率：<strong>${data.skill_coverage}</strong></div>
                    <div style="margin-top:6px">匹配方法：<strong>${data.method}</strong></div>
                </div>
            </div>
            <div style="margin-top:14px"><strong>匹配技能：</strong>${matched}</div>
            <div style="margin-top:8px"><strong>缺失技能：</strong>${missing}</div>
        `);
        drawGauge("gauge-canvas", data.score);
    } catch (e) {
        showError(resultEl, e.message);
    } finally {
        btn.disabled = false;
    }
}

// ========== 功能4：优化建议 ==========
async function runAdvice() {
    const resume = document.getElementById("advice-resume").value.trim();
    const job = document.getElementById("advice-job").value.trim();
    const resultEl = document.getElementById("advice-result");
    if (!resume || !job) { showError(resultEl, "请同时填写简历和岗位描述"); return; }

    const btn = event.target;
    btn.disabled = true;
    try {
        const data = await post("/advice/generate", { resume_text: resume, job_text: job });
        const list = data.advice.map((a, i) => `<li>${a}</li>`).join("");
        showResult(resultEl, `
            <div><strong>优化建议（${data.method === "llm" ? "大模型生成" : "规则模板"}）：</strong></div>
            <ul style="margin-top:10px;padding-left:20px">${list}</ul>
        `);
    } catch (e) {
        showError(resultEl, e.message);
    } finally {
        btn.disabled = false;
    }
}

// ========== 功能5：简历方向分类 ==========
async function runClassify() {
    const input = document.getElementById("cls-input").value.trim();
    const resultEl = document.getElementById("cls-result");
    if (!input) { showError(resultEl, "请输入简历文本"); return; }

    const btn = event.target;
    btn.disabled = true;
    try {
        const data = await post("/classify", { text: input });
        if (!data.available) {
            showError(resultEl, data.message || "分类模型未训练");
            return;
        }
        const top = data.top.map((x, i) => `
            <div class="cls-row">
                <div class="cls-label">${i === 0 ? "🏆" : ""} ${esc(x.label)}</div>
                <div class="cls-bar"><div class="cls-bar-fill" style="width:${(x.probability * 100).toFixed(0)}%"></div></div>
                <div class="cls-prob">${(x.probability * 100).toFixed(1)}%</div>
            </div>
        `).join("");
        showResult(resultEl, `
            <div class="cls-pred">预测方向：<span class="cls-big">${esc(data.label)}</span></div>
            <div class="cls-conf">置信度：${(data.confidence * 100).toFixed(1)}%</div>
            <div style="margin-top:14px; font-weight:600">Top 3 概率分布：</div>
            <div style="margin-top:8px">${top}</div>
        `);
    } catch (e) {
        showError(resultEl, e.message);
    } finally {
        btn.disabled = false;
    }
}

// ========== 职位广场（仿 BOSS 直聘） ==========
async function searchJobs() {
    const params = new URLSearchParams();
    const keyword = document.getElementById("mk-keyword").value.trim();
    const city = document.getElementById("mk-city").value;
    const experience = document.getElementById("mk-experience").value;
    const education = document.getElementById("mk-education").value;
    const industry = document.getElementById("mk-industry").value;
    const salaryMin = document.getElementById("mk-salary-min").value;
    const salaryMax = document.getElementById("mk-salary-max").value;
    const sort = document.getElementById("mk-sort").value;
    if (keyword) params.append("keyword", keyword);
    if (city) params.append("city", city);
    if (experience) params.append("experience", experience);
    if (education) params.append("education", education);
    if (industry) params.append("industry", industry);
    if (salaryMin) params.append("salary_min", salaryMin);
    if (salaryMax) params.append("salary_max", salaryMax);
    if (sort) params.append("sort", sort);

    const listEl = document.getElementById("market-list");
    try {
        let jobs = await get("/jobs/search?" + params.toString());
        if (onlyFav) jobs = jobs.filter((j) => favoriteIds.has(j.id));
        if (!jobs.length) {
            listEl.innerHTML = `<div class="market-empty">没有匹配的职位，试试放宽筛选条件。</div>`;
            return;
        }
        listEl.innerHTML = jobs.map(renderJobCard).join("");
    } catch (e) {
        listEl.innerHTML = `<div class="market-empty">⚠ ${esc(e.message)}</div>`;
    }
}

function renderJobCard(j) {
    const salary = (j.salary_min || j.salary_max)
        ? `${j.salary_min ?? "?"}-${j.salary_max ?? "?"}K`
        : "薪资面议";
    const benefits = (j.benefits || []).map((b) => `<span class="tag benefit">${esc(b)}</span>`).join("");
    const meta = [j.city, j.experience, j.education].filter(Boolean).join(" · ");
    const faved = favoriteIds.has(j.id);
    return `
        <div class="job-card" id="job-card-${j.id}">
            <div class="job-card-head">
                <button class="fav-btn ${faved ? "faved" : ""}" data-job="${j.id}" onclick="toggleFavorite(${j.id}, event)">${faved ? "⭐" : "☆"}</button>
                <div class="job-title" onclick="toggleJobDetail(${j.id})" style="flex:1">${esc(j.title)}</div>
                <div class="job-salary" onclick="toggleJobDetail(${j.id})">${esc(salary)}</div>
            </div>
            <div class="job-meta">${esc(meta)}</div>
            <div class="job-company">${esc(j.company || "某公司")}${j.industry ? " · " + esc(j.industry) : ""}</div>
            ${benefits ? `<div class="job-benefits">${benefits}</div>` : ""}
            <div class="job-detail" id="job-detail-${j.id}" style="display:none">
                <div class="job-jd-title">职位描述</div>
                <div class="job-jd">${esc(j.jd_text)}</div>
            </div>
        </div>
    `;
}

function toggleJobDetail(id) {
    const el = document.getElementById("job-detail-" + id);
    if (el) el.style.display = el.style.display === "none" ? "block" : "none";
}

function resetFilter() {
    document.getElementById("mk-keyword").value = "";
    document.getElementById("mk-city").value = "";
    document.getElementById("mk-experience").value = "";
    document.getElementById("mk-education").value = "";
    document.getElementById("mk-industry").value = "";
    document.getElementById("mk-salary-min").value = "";
    document.getElementById("mk-salary-max").value = "";
    document.getElementById("mk-sort").value = "default";
    searchJobs();
}

// ========== AI 匹配排序 ==========
let rankedJobs = null;

function toggleRankPanel() {
    const el = document.getElementById("rank-panel");
    const showing = el.style.display === "block";
    el.style.display = showing ? "none" : "block";
    if (!showing) loadResumeSelect("rank-resume-select");
}

// 把简历库的简历填充到指定下拉框
async function loadResumeSelect(selectId) {
    try {
        const rows = await get("/resumes");
        const sel = document.getElementById(selectId);
        if (!sel) return;
        sel.innerHTML = '<option value="">📂 从简历库选择（或直接粘贴）...</option>' +
            rows.map((r) => `<option value="${r.id}">${esc(r.title)}</option>`).join("");
    } catch (e) { /* 忽略 */ }
}

// 下拉选中某份简历后，把原文带进目标输入框
async function pickResume(selectId, targetId) {
    const id = document.getElementById(selectId).value;
    if (!id) return;
    try {
        const r = await get("/resumes/" + id);
        document.getElementById(targetId).value = r.raw_text;
    } catch (e) { alert(e.message); }
}

// 把岗位库的岗位填充到指定下拉框
async function loadJobSelect(selectId) {
    try {
        const rows = await get("/jobs");
        const sel = document.getElementById(selectId);
        if (!sel) return;
        sel.innerHTML = '<option value="">📂 从岗位库选择（或直接粘贴）...</option>' +
            rows.map((j) => `<option value="${j.id}">${esc(j.title)}${j.company ? " · " + esc(j.company) : ""}</option>`).join("");
    } catch (e) { /* 忽略 */ }
}

// 下拉选中某个岗位后，把 JD 带进目标输入框
async function pickJob(selectId, targetId) {
    const id = document.getElementById(selectId).value;
    if (!id) return;
    try {
        const j = await get("/jobs/" + id);
        document.getElementById(targetId).value = j.jd_text;
    } catch (e) { alert(e.message); }
}

async function pickResumeForRank() {
    const id = document.getElementById("rank-resume-select").value;
    if (!id) return;
    try {
        const r = await get("/resumes/" + id);
        document.getElementById("rank-resume").value = r.raw_text;
    } catch (e) { alert(e.message); }
}

async function rankJobs() {
    const resume = document.getElementById("rank-resume").value.trim();
    if (!resume) { alert("请先粘贴简历，或从简历库选择一份简历"); return; }
    const listEl = document.getElementById("market-list");
    listEl.innerHTML = '<div class="market-empty">🔄 正在计算简历与各岗位的匹配度（首次较慢）...</div>';
    try {
        let jobs = await post("/jobs/rank", { resume_text: resume });
        if (onlyFav) jobs = jobs.filter((j) => favoriteIds.has(j.id));
        rankedJobs = jobs;
        listEl.innerHTML = jobs.map(renderRankedCard).join("");
    } catch (e) {
        listEl.innerHTML = `<div class="market-empty">⚠ ${esc(e.message)}</div>`;
    }
}

function renderRankedCard(j) {
    const salary = (j.salary_min || j.salary_max)
        ? `${j.salary_min ?? "?"}-${j.salary_max ?? "?"}K`
        : "薪资面议";
    const meta = [j.city, j.experience, j.education].filter(Boolean).join(" · ");
    const matchColor = j.score >= 70 ? "#2ecc71" : (j.score >= 40 ? "#f39c12" : "#e74c3c");
    const benefits = (j.benefits || []).map((b) => `<span class="tag benefit">${esc(b)}</span>`).join("");
    const missing = (j.missing_skills || []).map((s) => `<span class="tag missing">${esc(s)}</span>`).join("") || "无";
    return `
        <div class="job-card">
            <div class="job-card-head">
                <button class="fav-btn ${favoriteIds.has(j.id) ? "faved" : ""}" data-job="${j.id}" onclick="toggleFavorite(${j.id}, event)">${favoriteIds.has(j.id) ? "⭐" : "☆"}</button>
                <div class="job-title" onclick="toggleJobDetail(${j.id})" style="flex:1">${esc(j.title)}</div>
                <div class="job-salary" onclick="toggleJobDetail(${j.id})">${esc(salary)}</div>
            </div>
            <div class="job-rank-row">
                <span class="match-badge" style="background:${matchColor}">匹配 ${j.score} 分</span>
                <span class="job-meta">${esc(meta)}</span>
            </div>
            <div class="job-company">${esc(j.company || "某公司")}${j.industry ? " · " + esc(j.industry) : ""}</div>
            ${benefits ? `<div class="job-benefits">${benefits}</div>` : ""}
            <div class="job-miss" style="margin-top:8px"><strong>缺失技能：</strong>${missing}</div>
            <div class="job-detail" id="job-detail-${j.id}" style="display:none">
                <div class="job-jd-title">职位描述</div>
                <div class="job-jd">${esc(j.jd_text)}</div>
            </div>
        </div>
    `;
}

function clearRank() {
    rankedJobs = null;
    document.getElementById("rank-resume").value = "";
    document.getElementById("rank-resume-select").value = "";
    searchJobs();
}

// ========== 职位收藏 ==========
let favoriteIds = new Set();
let onlyFav = false;

async function loadFavoriteIds() {
    try {
        const favs = await get("/favorites");
        favoriteIds = new Set(favs.map((f) => f.job_id));
    } catch (e) {
        favoriteIds = new Set();
    }
}

async function toggleFavorite(jobId, event) {
    if (event) event.stopPropagation();
    try {
        if (favoriteIds.has(jobId)) {
            await del("/favorites/" + jobId);
            favoriteIds.delete(jobId);
        } else {
            await post("/favorites/" + jobId, {});
            favoriteIds.add(jobId);
        }
        updateFavButtons();
    } catch (e) {
        alert(e.message);
    }
}

function updateFavButtons() {
    document.querySelectorAll(".fav-btn").forEach((btn) => {
        const id = parseInt(btn.dataset.job);
        const faved = favoriteIds.has(id);
        btn.textContent = faved ? "⭐" : "☆";
        btn.classList.toggle("faved", faved);
    });
}

function toggleOnlyFav() {
    onlyFav = !onlyFav;
    const btn = document.getElementById("fav-filter-btn");
    btn.textContent = onlyFav ? "⭐ 已开启收藏筛选" : "⭐ 只看收藏";
    btn.style.background = onlyFav ? "#3a7bd5" : "";
    btn.style.color = onlyFav ? "#fff" : "";
    if (rankedJobs) {
        const listEl = document.getElementById("market-list");
        const jobs = onlyFav ? rankedJobs.filter((j) => favoriteIds.has(j.id)) : rankedJobs;
        listEl.innerHTML = jobs.length ? jobs.map(renderRankedCard).join("") : '<div class="market-empty">暂无收藏的职位。</div>';
    } else {
        searchJobs();
    }
}

// ========== 人才搜索（岗位→简历反向匹配） ==========
async function runTalentSearch() {
    const jd = document.getElementById("talent-jd").value.trim();
    const topk = document.getElementById("talent-topk").value;
    const resultEl = document.getElementById("talent-result");
    if (!jd) { showError(resultEl, "请输入岗位描述"); return; }

    const btn = document.getElementById("talent-btn");
    btn.disabled = true;
    resultEl.className = "result";
    resultEl.innerHTML = `<div class="pipe-step loading">🔄 正在从简历库检索匹配人才...</div>`;

    try {
        const data = await post("/talents/search", { jd_text: jd, top_k: parseInt(topk) || 10 });
        if (!data.talents.length) {
            showResult(resultEl, "简历库为空，请先在「简历库」tab 导入简历。");
            return;
        }
        const list = data.talents.map((t, i) => {
            const color = t.score >= 70 ? "#2ecc71" : (t.score >= 40 ? "#f39c12" : "#e74c3c");
            const matched = (t.matched_skills || []).map((s) => `<span class="tag matched">${esc(s.job_skill)}</span>`).join("") || "无";
            const missing = (t.missing_skills || []).map((s) => `<span class="tag missing">${esc(s)}</span>`).join("") || "无";
            const meta = [t.education, t.years, t.position].filter(Boolean).join(" · ");
            return `
                <div class="talent-item ${i === 0 ? "talent-top" : ""}">
                    <div class="talent-head">
                        <div class="talent-name">${i + 1}. ${esc(t.name || t.title)}</div>
                        <div class="talent-score" style="color:${color}">${t.score} 分</div>
                    </div>
                    ${meta ? `<div class="talent-meta">${esc(meta)}</div>` : ""}
                    <div class="talent-tags" style="margin-top:6px"><strong>命中技能：</strong>${matched}</div>
                    <div class="talent-tags" style="margin-top:4px"><strong>缺失技能：</strong>${missing}</div>
                </div>
            `;
        }).join("");
        showResult(resultEl, `
            <div class="rec-summary">共 <strong>${data.total}</strong> 份简历，按匹配度降序排列，以下是 Top ${data.talents.length}</div>
            ${list}
        `);
    } catch (e) {
        showError(resultEl, e.message);
    } finally {
        btn.disabled = false;
    }
}

// ========== 简历诊断报告 ==========
async function runReport() {
    const resume = document.getElementById("report-resume").value.trim();
    const job = document.getElementById("report-job").value.trim();
    const resultEl = document.getElementById("report-result");
    if (!resume) { showError(resultEl, "请输入简历文本"); return; }

    const btn = document.getElementById("report-btn");
    btn.disabled = true;
    resultEl.className = "result";
    resultEl.innerHTML = `<div class="pipe-step loading">🔄 正在生成诊断报告（聚合多个 NLP 功能，首次较慢）...</div>`;

    try {
        const data = await post("/report/resume", { resume_text: resume, job_text: job || null });

        // 实体画像
        const entityHtml = Object.entries(data.entities || {}).map(([label, vals]) =>
            `<span class="tag entity">${esc(label)}：${esc(vals.join("、"))}</span>`
        ).join("") || '<span class="tag">未抽取到实体</span>';

        // 关键词
        const kwHtml = (data.keywords || []).map((k) => `<span class="tag skill">${esc(k)}</span>`).join("") || "无";

        // 分类
        const cls = data.classification;
        const clsHtml = cls
            ? `预测方向：<strong>${esc(cls.label)}</strong>（置信度 ${(cls.confidence * 100).toFixed(1)}%）`
            : "分类模型未训练";

        // 信息完整度
        const quality = data.quality || { score: 0, dims: [] };
        const qColor = quality.score >= 70 ? "#2ecc71" : (quality.score >= 40 ? "#f39c12" : "#e74c3c");
        const dimsHtml = (quality.dims || []).map((d) =>
            `<span class="tag ${d.hit ? "matched" : "missing"}">${esc(d.dim)}${d.hit ? " ✓" : " ✗"}</span>`
        ).join("");

        // 匹配分析
        let matchHtml = "";
        if (data.match) {
            const m = data.match;
            const matched = (m.matched_skills || []).map((s) => `<span class="tag matched">${esc(s.job_skill)}←${esc(s.resume_skill)}</span>`).join("") || "无";
            const missing = (m.missing_skills || []).map((s) => `<span class="tag missing">${esc(s)}</span>`).join("") || "无";
            matchHtml = `
                <div class="report-section">
                    <div class="report-title">③ 岗位匹配分析</div>
                    <div class="report-score-row">
                        <div class="report-score-num" style="color:${m.score >= 70 ? "#2ecc71" : (m.score >= 40 ? "#f39c12" : "#e74c3c")}">${m.score}</div>
                        <div style="flex:1">
                            <div>综合匹配分</div>
                            <div style="color:#999;font-size:13px">语义相似度 ${m.semantic_similarity} · 技能覆盖率 ${m.skill_coverage} · 方法 ${esc(m.method)}</div>
                        </div>
                    </div>
                    <div style="margin-top:10px"><strong>命中技能：</strong>${matched}</div>
                    <div style="margin-top:6px"><strong>缺失技能：</strong>${missing}</div>
                </div>`;
        }

        // 优化建议
        let adviceHtml = "";
        if (data.advice) {
            const list = data.advice.map((a) => `<li>${esc(a)}</li>`).join("");
            adviceHtml = `
                <div class="report-section">
                    <div class="report-title">④ 优化建议（${data.advice_method === "llm" ? "大模型生成" : "规则模板"}）</div>
                    <ul style="padding-left:20px;line-height:1.9">${list}</ul>
                </div>`;
        }

        showResult(resultEl, `
            <div class="report-header">
                <div class="report-title-big">📋 简历诊断报告</div>
                <div class="report-score-num" style="color:${qColor}">${quality.score}<span style="font-size:13px;color:#999"> / 100 完整度</span></div>
            </div>
            <div class="report-section">
                <div class="report-title">① 基本信息画像</div>
                <div style="margin-top:8px">${entityHtml}</div>
                <div style="margin-top:10px;color:#999;font-size:13px">信息完整度维度：${dimsHtml}</div>
            </div>
            <div class="report-section">
                <div class="report-title">② 技能关键词 & 方向分类</div>
                <div style="margin-top:8px">${kwHtml}</div>
                <div style="margin-top:10px">${clsHtml}</div>
            </div>
            ${matchHtml}
            ${adviceHtml}
        `);
    } catch (e) {
        showError(resultEl, e.message);
    } finally {
        btn.disabled = false;
    }
}

// ========== 求职助手（RAG 问答） ==========
function initChat() {
    const box = document.getElementById("chat-box");
    if (box && box.children.length === 0) {
        appendChat("bot", "你好，我是求职助手 🤖 我可以帮你：推荐岗位、查薪资、看城市分布、了解技能要求、准备面试、优化简历。试着问我，比如「有哪些算法岗位」。");
    }
}

function appendChat(role, text) {
    const box = document.getElementById("chat-box");
    const div = document.createElement("div");
    div.className = "chat-msg " + (role === "user" ? "chat-user" : "chat-bot");
    div.innerHTML = text;
    box.appendChild(div);
    box.scrollTop = box.scrollHeight;
}

async function sendChat() {
    const input = document.getElementById("chat-input");
    const msg = input.value.trim();
    if (!msg) return;
    input.value = "";
    appendChat("user", esc(msg));
    const thinking = document.createElement("div");
    thinking.className = "chat-msg chat-bot";
    thinking.textContent = "🤔 思考中...";
    document.getElementById("chat-box").appendChild(thinking);
    try {
        const data = await post("/chat", { message: msg });
        thinking.remove();
        let html = esc(data.answer).replace(/\n/g, "<br>");
        if (data.retrieved && data.retrieved.length) {
            html += `<div class="chat-sources">检索依据（${data.method === "llm" ? "大模型+检索" : "模板+检索"}）· 召回 ${data.retrieved.length} 个岗位</div>`;
        }
        appendChat("bot", html);
    } catch (e) {
        thinking.remove();
        appendChat("bot", "⚠ " + esc(e.message));
    }
}

// ========== 面试题生成 ==========
async function runInterview() {
    const jd = document.getElementById("iv-job").value.trim();
    const count = document.getElementById("iv-count").value;
    const resultEl = document.getElementById("iv-result");
    if (!jd) { showError(resultEl, "请输入岗位描述"); return; }

    const btn = event.target;
    btn.disabled = true;
    resultEl.className = "result";
    resultEl.innerHTML = `<div class="pipe-step loading">🔄 正在分析 JD 技能并生成面试题...</div>`;

    try {
        const data = await post("/interview/questions", { job_text: jd, count: parseInt(count) || 8 });
        const skills = (data.skills || []).map((s) => `<span class="tag skill">${esc(s)}</span>`).join("") || "无";
        const tech = (data.tech || []).map((q, i) => `<li>${esc(q)}</li>`).join("");
        const project = (data.project || []).map((q, i) => `<li>${esc(q)}</li>`).join("");
        const behavior = (data.behavior || []).map((q, i) => `<li>${esc(q)}</li>`).join("");
        showResult(resultEl, `
            <div class="report-section">
                <div class="report-title">识别到的核心技能</div>
                <div style="margin-top:8px">${skills}</div>
            </div>
            <div class="report-section">
                <div class="report-title">🛠 技术面试题（${(data.tech || []).length} 道）</div>
                <ol style="padding-left:20px;line-height:1.9">${tech}</ol>
            </div>
            <div class="report-section">
                <div class="report-title">📌 项目面试题</div>
                <ol style="padding-left:20px;line-height:1.9">${project}</ol>
            </div>
            <div class="report-section">
                <div class="report-title">🤝 行为面试题</div>
                <ol style="padding-left:20px;line-height:1.9">${behavior}</ol>
            </div>
        `);
    } catch (e) {
        showError(resultEl, e.message);
    } finally {
        btn.disabled = false;
    }
}

// ========== 数据看板 ==========
async function loadStats() {
    try {
        const s = await get("/stats");
        document.getElementById("stat-jobs").textContent = s.job_count;
        document.getElementById("stat-resumes").textContent = s.resume_count;
        document.getElementById("stat-matches").textContent = s.match_count;
        document.getElementById("stat-favs").textContent = s.favorite_count;
        document.getElementById("stat-avg").textContent = s.avg_salary;
        document.getElementById("chart-city").innerHTML = renderBarChart(s.city_dist);
        document.getElementById("chart-industry").innerHTML = renderBarChart(s.industry_dist);
        document.getElementById("chart-salary").innerHTML = renderBarChart(Object.fromEntries((s.salary_dist || []).map((x) => [x.range, x.count])));
        document.getElementById("chart-exp").innerHTML = renderBarChart(s.exp_dist);
    } catch (e) { /* 忽略 */ }
}

function renderBarChart(dist) {
    const entries = Object.entries(dist || {}).sort((a, b) => b[1] - a[1]);
    if (!entries.length) return '<div class="market-empty">暂无数据</div>';
    const max = Math.max(...entries.map((e) => e[1]), 1);
    return entries.map(([label, count]) => `
        <div class="bar-row">
            <div class="bar-label">${esc(label)}</div>
            <div class="bar-track"><div class="bar-fill" style="width:${(count / max * 100).toFixed(0)}%"></div></div>
            <div class="bar-count">${count}</div>
        </div>
    `).join("");
}
