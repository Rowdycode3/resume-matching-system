/**
 * ResuMatch AI — Upload Page JavaScript
 * Handles: drag-and-drop, resume upload, job-description upload, matching
 */

'use strict';

document.addEventListener('DOMContentLoaded', () => {

    // ── State ────────────────────────────────────────────────────────────────────
    let selectedResumes = [];   // File objects
    let lastJobId = null; // ID of the most recently saved job

    // ── Element refs ─────────────────────────────────────────────────────────────
    const resumeDropZone = document.getElementById('resumeDropZone');
    const resumeInput = document.getElementById('resumeInput');
    const resumeFileList = document.getElementById('resumeFileList');
    const uploadResumesBtn = document.getElementById('uploadResumesBtn');
    const resumeProgress = document.getElementById('resumeProgress');
    const resumeProgressFill = document.getElementById('resumeProgressFill');
    const resumeProgressText = document.getElementById('resumeProgressText');
    const resumeUploadResults = document.getElementById('resumeUploadResults');
    const resumeCountBadge = document.getElementById('resumeCount');

    const jdDropZone = document.getElementById('jdDropZone');
    const jdFileInput = document.getElementById('jdFileInput');
    const jdFileName = document.getElementById('jdFileName');
    const jobTitle = document.getElementById('jobTitle');
    const jobCompany = document.getElementById('jobCompany');
    const jobText = document.getElementById('jobText');
    const jdCharCount = document.getElementById('jdCharCount');
    const uploadJobBtn = document.getElementById('uploadJobBtn');
    const jobUploadResult = document.getElementById('jobUploadResult');

    const matchSection = document.getElementById('matchSection');
    const matchResumeCount = document.getElementById('matchResumeCount');
    const matchJobName = document.getElementById('matchJobName');
    const runMatchBtn = document.getElementById('runMatchBtn');
    const matchProgress = document.getElementById('matchProgress');

    const tabText = document.getElementById('tabText');
    const tabFile = document.getElementById('tabFile');
    const tabTextContent = document.getElementById('tabTextContent');
    const tabFileContent = document.getElementById('tabFileContent');

    // ── Helpers ──────────────────────────────────────────────────────────────────
    function fmtSize(bytes) {
        if (bytes < 1024) return bytes + ' B';
        if (bytes < 1048576) return (bytes / 1024).toFixed(1) + ' KB';
        return (bytes / 1048576).toFixed(1) + ' MB';
    }

    function fileIcon(name) {
        const ext = name.split('.').pop().toLowerCase();
        if (ext === 'pdf') return 'bi-file-earmark-pdf-fill';
        if (ext === 'docx') return 'bi-file-earmark-word-fill';
        return 'bi-file-earmark-text-fill';
    }

    function renderFileList() {
        resumeFileList.innerHTML = '';
        selectedResumes.forEach((file, idx) => {
            const item = document.createElement('div');
            item.className = 'file-item';
            item.innerHTML = `
        <i class="bi ${fileIcon(file.name)}"></i>
        <span class="file-item-name" title="${file.name}">${file.name}</span>
        <span class="file-item-size">${fmtSize(file.size)}</span>
        <button class="file-remove" data-idx="${idx}" title="Remove">
          <i class="bi bi-x-circle"></i>
        </button>`;
            resumeFileList.appendChild(item);
        });

        resumeFileList.querySelectorAll('.file-remove').forEach(btn => {
            btn.addEventListener('click', e => {
                const i = parseInt(e.currentTarget.dataset.idx);
                selectedResumes.splice(i, 1);
                renderFileList();
                syncResumeState();
            });
        });
    }

    function syncResumeState() {
        const count = selectedResumes.length;
        uploadResumesBtn.disabled = count === 0;
        if (resumeCountBadge) resumeCountBadge.textContent = count + (count === 1 ? ' resume' : ' resumes');
        if (matchResumeCount) matchResumeCount.textContent = count + (count === 1 ? ' resume ready' : ' resumes ready');
        refreshMatchSection();
    }

    function refreshMatchSection() {
        if (!matchSection) return;
        const hasJob = !!lastJobId;
        const hasResumes = selectedResumes.length > 0;
        matchSection.style.removeProperty('display');
        if (hasJob || hasResumes) {
            matchSection.style.display = 'block';
        } else {
            matchSection.style.display = 'none';
        }
    }

    // ── Resume drop zone ─────────────────────────────────────────────────────────
    function addFiles(files) {
        const allowed = ['pdf', 'docx', 'txt'];
        Array.from(files).forEach(f => {
            const ext = f.name.split('.').pop().toLowerCase();
            if (!allowed.includes(ext)) {
                window.RMA && window.RMA.showToast(`${f.name}: unsupported file type`, 'error');
                return;
            }
            if (f.size > 16 * 1024 * 1024) {
                window.RMA && window.RMA.showToast(`${f.name}: exceeds 16 MB limit`, 'error');
                return;
            }
            // Avoid duplicates by name
            if (!selectedResumes.find(r => r.name === f.name)) {
                selectedResumes.push(f);
            }
        });
        renderFileList();
        syncResumeState();
    }

    resumeDropZone.addEventListener('click', () => resumeInput.click());
    resumeInput.addEventListener('change', e => addFiles(e.target.files));

    resumeDropZone.addEventListener('dragover', e => { e.preventDefault(); resumeDropZone.classList.add('drag-over'); });
    resumeDropZone.addEventListener('dragleave', () => resumeDropZone.classList.remove('drag-over'));
    resumeDropZone.addEventListener('drop', e => {
        e.preventDefault(); resumeDropZone.classList.remove('drag-over');
        addFiles(e.dataTransfer.files);
    });

    // ── Upload resumes ───────────────────────────────────────────────────────────
    uploadResumesBtn.addEventListener('click', async () => {
        if (!selectedResumes.length) return;

        uploadResumesBtn.disabled = true;
        resumeProgress.classList.remove('d-none');
        resumeProgressFill.style.width = '0%';
        resumeProgressText.textContent = 'Uploading…';
        resumeUploadResults.innerHTML = '';

        const formData = new FormData();
        selectedResumes.forEach(f => formData.append('resumes', f));

        try {
            // Simulate incremental progress
            let pct = 0;
            const ticker = setInterval(() => {
                pct = Math.min(pct + 8, 88);
                resumeProgressFill.style.width = pct + '%';
            }, 180);

            const resp = await fetch('/api/upload/resumes', { method: 'POST', body: formData });
            clearInterval(ticker);
            resumeProgressFill.style.width = '100%';
            resumeProgressText.textContent = 'Processing…';

            const data = await resp.json();
            setTimeout(() => resumeProgress.classList.add('d-none'), 600);

            if (resp.ok && data.success) {
                let html = `<div class="upload-result success">
          <strong><i class="bi bi-check-circle-fill me-1"></i>${data.message}</strong>`;

                if (data.uploaded.length) {
                    html += '<ul>';
                    data.uploaded.forEach(u => {
                        html += `<li><strong>${u.candidate_name || u.filename}</strong>`;
                        if (u.skills && u.skills.length) {
                            html += ` — <em>${u.skills.slice(0, 5).join(', ')}</em>`;
                        }
                        html += '</li>';
                    });
                    html += '</ul>';
                }
                if (data.errors && data.errors.length) {
                    html += `<div style="margin-top:8px;color:#fb923c"><strong>Warnings:</strong><ul>`;
                    data.errors.forEach(e => html += `<li>${e}</li>`);
                    html += '</ul></div>';
                }
                html += '</div>';
                resumeUploadResults.innerHTML = html;

                // Clear uploaded files from staging
                selectedResumes = [];
                renderFileList();
                syncResumeState();
                uploadResumesBtn.disabled = true;

                window.RMA && window.RMA.showToast(data.message);
            } else {
                resumeUploadResults.innerHTML = `<div class="upload-result error">
          <i class="bi bi-exclamation-triangle-fill me-1"></i>${data.error || 'Upload failed'}</div>`;
                uploadResumesBtn.disabled = false;
            }
        } catch (err) {
            resumeProgress.classList.add('d-none');
            resumeUploadResults.innerHTML = `<div class="upload-result error">
        <i class="bi bi-wifi-off me-1"></i>Network error — ${err.message}</div>`;
            uploadResumesBtn.disabled = false;
        }
    });

    // ── JD Tabs ──────────────────────────────────────────────────────────────────
    [tabText, tabFile].forEach(btn => {
        btn && btn.addEventListener('click', () => {
            tabText.classList.toggle('active', btn === tabText);
            tabFile.classList.toggle('active', btn === tabFile);
            tabTextContent.classList.toggle('d-none', btn !== tabText);
            tabFileContent.classList.toggle('d-none', btn !== tabFile);
        });
    });

    // Character counter
    jobText && jobText.addEventListener('input', () => {
        if (jdCharCount) jdCharCount.textContent = jobText.value.length.toLocaleString();
    });

    // JD file drop zone
    if (jdDropZone && jdFileInput) {
        jdDropZone.addEventListener('click', () => jdFileInput.click());
        jdDropZone.addEventListener('dragover', e => { e.preventDefault(); jdDropZone.classList.add('drag-over'); });
        jdDropZone.addEventListener('dragleave', () => jdDropZone.classList.remove('drag-over'));
        jdDropZone.addEventListener('drop', e => {
            e.preventDefault(); jdDropZone.classList.remove('drag-over');
            if (e.dataTransfer.files[0]) { jdFileInput.files = e.dataTransfer.files; showJdFilename(e.dataTransfer.files[0].name); }
        });
        jdFileInput.addEventListener('change', () => {
            if (jdFileInput.files[0]) showJdFilename(jdFileInput.files[0].name);
        });
    }

    function showJdFilename(name) {
        if (!jdFileName) return;
        jdFileName.classList.remove('d-none');
        jdFileName.innerHTML = `<i class="bi bi-file-earmark-text-fill"></i>${name}`;
    }

    // ── Upload Job Description ────────────────────────────────────────────────────
    uploadJobBtn && uploadJobBtn.addEventListener('click', async () => {
        const title = jobTitle ? jobTitle.value.trim() : '';
        const company = jobCompany ? jobCompany.value.trim() : '';
        const text = jobText ? jobText.value.trim() : '';
        const file = jdFileInput && jdFileInput.files[0];
        const isFileTab = tabFile && tabFile.classList.contains('active');

        if (!title) {
            window.RMA && window.RMA.showToast('Please enter a job title', 'error');
            jobTitle && jobTitle.focus(); return;
        }
        if (!isFileTab && !text) {
            window.RMA && window.RMA.showToast('Please paste the job description text', 'error');
            jobText && jobText.focus(); return;
        }
        if (isFileTab && !file) {
            window.RMA && window.RMA.showToast('Please select a file for the job description', 'error'); return;
        }

        uploadJobBtn.disabled = true;
        uploadJobBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Saving…';
        jobUploadResult.innerHTML = '';

        const formData = new FormData();
        formData.append('job_title', title);
        formData.append('company', company);
        if (isFileTab && file) formData.append('job_file', file);
        else formData.append('job_text', text);

        try {
            const resp = await fetch('/api/upload/job', { method: 'POST', body: formData });
            const data = await resp.json();

            if (resp.ok && data.success) {
                lastJobId = data.job_id;
                if (matchJobName) matchJobName.textContent = data.job_title;

                let skillsHtml = '';
                if (data.required_skills && data.required_skills.length) {
                    skillsHtml = '<div style="margin-top:8px;display:flex;flex-wrap:wrap;gap:4px;">' +
                        data.required_skills.slice(0, 12).map(s => `<span class="keyword-tag">${s}</span>`).join('') +
                        '</div>';
                }
                jobUploadResult.innerHTML = `<div class="upload-result success">
          <strong><i class="bi bi-check-circle-fill me-1"></i>${data.message}</strong>
          ${skillsHtml}
        </div>`;

                refreshMatchSection();
                window.RMA && window.RMA.showToast(data.message);
            } else {
                jobUploadResult.innerHTML = `<div class="upload-result error">
          <i class="bi bi-exclamation-triangle-fill me-1"></i>${data.error || 'Failed to save job'}</div>`;
            }
        } catch (err) {
            jobUploadResult.innerHTML = `<div class="upload-result error">
        <i class="bi bi-wifi-off me-1"></i>Network error — ${err.message}</div>`;
        } finally {
            uploadJobBtn.disabled = false;
            uploadJobBtn.innerHTML = '<i class="bi bi-briefcase-fill me-2"></i>Save Job Description';
        }
    });

    // ── Run Matching ──────────────────────────────────────────────────────────────
    runMatchBtn && runMatchBtn.addEventListener('click', async () => {
        if (!lastJobId) {
            window.RMA && window.RMA.showToast('Please save a job description first', 'error'); return;
        }

        runMatchBtn.disabled = true;
        runMatchBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Matching…';
        if (matchProgress) matchProgress.classList.remove('d-none');

        try {
            const resp = await fetch('/api/match', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ job_id: lastJobId })
            });
            const data = await resp.json();
            if (matchProgress) matchProgress.classList.add('d-none');

            if (resp.ok && data.success) {
                window.RMA && window.RMA.showToast(`Matching complete! ${data.total_resumes} resume(s) ranked.`);
                // Redirect to results
                setTimeout(() => { window.location.href = `/results?job_id=${lastJobId}`; }, 800);
            } else {
                window.RMA && window.RMA.showToast(data.error || 'Matching failed', 'error');
                runMatchBtn.disabled = false;
                runMatchBtn.innerHTML = '<i class="bi bi-lightning-charge-fill me-2"></i>Run AI Match';
            }
        } catch (err) {
            if (matchProgress) matchProgress.classList.add('d-none');
            window.RMA && window.RMA.showToast('Network error — ' + err.message, 'error');
            runMatchBtn.disabled = false;
            runMatchBtn.innerHTML = '<i class="bi bi-lightning-charge-fill me-2"></i>Run AI Match';
        }
    });

});
