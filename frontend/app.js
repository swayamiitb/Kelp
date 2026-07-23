/**
 * KELP Deal Flow UI - JavaScript Controller
 * ==========================================
 * Handles file upload, API calls, WebSocket progress, and UI state
 * 
 * UPDATED: Multi-file upload with universal parsing support
 * UPDATED: Server-side file caching - no need to re-upload files!
 */

// API Configuration
const API_BASE = 'http://localhost:8000';
const WS_BASE = 'ws://localhost:8000';

// State
let currentFiles = []; // Changed from currentFile to support multiple files
let currentSessionId = null; // Session ID for cached files (no re-upload needed!)
let currentJobId = null;
let progressWebSocket = null;
let startTime = null;
let timerInterval = null;

// ============================================
// Initialization
// ============================================

document.addEventListener('DOMContentLoaded', () => {
    initDropZone();
    checkAPIHealth();
    loadJobs();
});

async function checkAPIHealth() {
    const statusIndicator = document.getElementById('aiStatus');
    const statusDot = statusIndicator.querySelector('.status-dot');
    const statusText = statusIndicator.querySelector('.status-text');

    try {
        const response = await fetch(`${API_BASE}/api/v1/health`);
        const data = await response.json();

        if (data.janus_available) {
            statusDot.style.background = '#22c55e';
            statusDot.style.boxShadow = '0 0 12px #22c55e';
            statusText.textContent = 'Janus AI Ready';
        } else {
            // Even without Janus, we have web intelligence
            statusDot.style.background = '#00bcd4';
            statusDot.style.boxShadow = '0 0 12px #00bcd4';
            statusText.textContent = 'Web Intel Active';
        }
    } catch (error) {
        statusDot.style.background = '#ef4444';
        statusDot.style.boxShadow = '0 0 12px #ef4444';
        statusText.textContent = 'API Offline';
        console.error('API Health Check Failed:', error);
    }
}

// ============================================
// Multi-File Upload
// ============================================

function initDropZone() {
    const dropZone = document.getElementById('dropZone');
    const fileInput = document.getElementById('fileInput');

    // Debug: Log if elements are found
    console.log('🔧 initDropZone called');
    console.log('   dropZone:', dropZone ? 'FOUND' : 'NOT FOUND');
    console.log('   fileInput:', fileInput ? 'FOUND' : 'NOT FOUND');

    if (!dropZone || !fileInput) {
        console.error('❌ Upload elements not found! dropZone:', dropZone, 'fileInput:', fileInput);
        return;
    }

    // Drag and drop events
    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, preventDefaults);
    });

    function preventDefaults(e) {
        e.preventDefault();
        e.stopPropagation();
    }

    ['dragenter', 'dragover'].forEach(eventName => {
        dropZone.addEventListener(eventName, () => {
            dropZone.classList.add('drag-over');
        });
    });

    ['dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, () => {
            dropZone.classList.remove('drag-over');
        });
    });

    dropZone.addEventListener('drop', handleDrop);
    fileInput.addEventListener('change', handleFileSelect);
    dropZone.addEventListener('click', () => fileInput.click());

    console.log('✅ Drop zone initialized successfully');
}

function handleDrop(e) {
    const files = Array.from(e.dataTransfer.files);
    if (files.length > 0) {
        handleMultipleFiles(files);
    }
}

function handleFileSelect(e) {
    console.log('📂 handleFileSelect triggered', e.target.files);
    const files = Array.from(e.target.files);
    console.log(`📂 Selected ${files.length} file(s):`, files.map(f => f.name));
    if (files.length > 0) {
        handleMultipleFiles(files);
    } else {
        console.warn('⚠️ No files in selection event');
    }
}

function handleMultipleFiles(files) {
    console.log('📁 handleMultipleFiles called with', files.length, 'files');

    // Add new files to existing collection
    currentFiles = [...currentFiles, ...files];
    console.log('   Total files now:', currentFiles.length);

    // Update UI
    updateFilesPreview();

    // Enable generate button but mark as "uploading" until cache is ready
    const generateBtn = document.getElementById('generateBtn');
    if (generateBtn) {
        generateBtn.disabled = false;
        generateBtn.innerHTML = '<span class="btn-icon">⏳</span> Caching Files...';
    }

    // Reset session since we have new files
    currentSessionId = null;
    window.isUploadingFiles = true;

    // IMMEDIATELY upload files to get session_id (so no re-upload needed for generation)
    // This also triggers AI prompt recommendations
    if (currentFiles.length > 0) {
        // Debounce - wait a moment in case more files are being added
        clearTimeout(window.promptRecommendationTimeout);
        window.promptRecommendationTimeout = setTimeout(async () => {
            await uploadAndCacheFiles(currentFiles);
            window.isUploadingFiles = false;
            // Update button after caching completes
            if (currentSessionId) {
                generateBtn.innerHTML = '<span class="btn-icon">🚀</span> Generate Teaser (Files Cached ✓)';
            } else {
                generateBtn.innerHTML = '<span class="btn-icon">🚀</span> Generate Teaser';
            }
        }, 500);
    }

    showNotification(`${files.length} file(s) added. Total: ${currentFiles.length} files.`, 'success');
}

/**
 * Upload files to server and cache them with a session ID.
 * This ensures files are only uploaded ONCE and can be reused for generation.
 */
async function uploadAndCacheFiles(files) {
    console.log('🚀 uploadAndCacheFiles called with', files.length, 'files');

    const recommendationsSection = document.getElementById('promptRecommendations');
    const loadingEl = document.getElementById('promptsLoading');
    const listEl = document.getElementById('promptsList');

    // Verify elements exist before proceeding
    if (!recommendationsSection || !loadingEl || !listEl) {
        console.error('❌ Required DOM elements not found:', {
            recommendationsSection: !!recommendationsSection,
            loadingEl: !!loadingEl,
            listEl: !!listEl
        });
        showNotification('UI elements missing. Proceeding with upload...', 'warning');
        // Still attempt file upload even without UI feedback
    }

    // Show section with loading state (with null checks)
    if (recommendationsSection) recommendationsSection.style.display = 'block';
    if (loadingEl) {
        loadingEl.style.display = 'flex';
        loadingEl.innerHTML = `
            <div class="mini-spinner"></div>
            <span>Uploading & analyzing ${files.length} file(s)...</span>
        `;
    }
    if (listEl) listEl.innerHTML = '';

    try {
        const formData = new FormData();

        // Add all files
        files.forEach(file => {
            formData.append('files', file);
        });

        console.log(`📤 Uploading ${files.length} files to server at ${API_BASE}/api/v1/recommend-prompts-multi...`);
        console.log('📦 FormData entries:', [...formData.entries()].map(([k, v]) => `${k}: ${v.name || v}`));

        const response = await fetch(`${API_BASE}/api/v1/recommend-prompts-multi`, {
            method: 'POST',
            body: formData
        });

        console.log(`📬 Response status: ${response.status} ${response.statusText}`);

        if (!response.ok) {
            const errorText = await response.text();
            console.error('❌ Upload failed response:', errorText);
            throw new Error(`Upload failed: ${response.status} - ${errorText}`);
        }

        const data = await response.json();

        // CRITICAL: Store session ID for reuse in generation
        if (data.session_id) {
            currentSessionId = data.session_id;
            console.log(`✅ Files cached on server! Session: ${currentSessionId}`);
            showNotification(`Files uploaded & cached. Ready to generate!`, 'success');

            // Update Generate button to show files are cached
            const generateBtn = document.getElementById('generateBtn');
            if (generateBtn) {
                generateBtn.innerHTML = '<span class="btn-icon">🚀</span> Generate Teaser (Files Cached ✓)';
            }
        } else {
            console.warn('⚠️ No session_id returned from server');
        }

        // Hide loading, show prompts
        loadingEl.style.display = 'none';

        if (data.prompts && data.prompts.length > 0) {
            renderPromptSuggestions(data.prompts, listEl, data.data_insights);

            const subtitle = document.querySelector('.recommendations-subtitle');
            if (subtitle) {
                const filesText = data.files_analyzed > 1 ? `${data.files_analyzed} files` : '1 file';
                subtitle.textContent = `✓ ${filesText} cached • ${data.source === 'janus_deep_analysis' ? 'AI-powered' : 'Data-driven'} suggestions`;
            }

            if (data.data_insights) {
                showDataInsightsSummary(data.data_insights);
            }
        } else {
            listEl.innerHTML = '<div class="recommendations-loading"><span>Files uploaded. No specific suggestions available.</span></div>';
        }

    } catch (error) {
        console.error('❌ File upload/cache error:', error);
        console.error('Error stack:', error.stack);

        // Display error in UI with null checks
        if (loadingEl) loadingEl.style.display = 'none';
        if (listEl) listEl.innerHTML = `<div class="recommendations-loading"><span style="color: #f59e0b;">⚠️ Upload issue: ${error.message}. Files will be re-uploaded when generating.</span></div>`;

        showNotification(`Upload issue: ${error.message}`, 'warning');

        // Don't block generation - files will be uploaded directly if session fails
        currentSessionId = null;
    }
}

function updateFilesPreview() {
    console.log('🔄 updateFilesPreview called, currentFiles:', currentFiles.length);

    const dropZone = document.getElementById('dropZone');
    const filesPreview = document.getElementById('filesPreview');
    const filesList = document.getElementById('filesList');
    const filesCount = document.getElementById('filesCount');
    const filesTotalSize = document.getElementById('filesTotalSize');

    console.log('   Elements found:', {
        dropZone: !!dropZone,
        filesPreview: !!filesPreview,
        filesList: !!filesList,
        filesCount: !!filesCount,
        filesTotalSize: !!filesTotalSize
    });

    if (!filesPreview || !dropZone) {
        console.error('❌ Critical elements not found!');
        return;
    }

    if (currentFiles.length === 0) {
        dropZone.style.display = 'block';
        filesPreview.style.display = 'none';
        return;
    }

    // Hide drop zone, show files preview
    dropZone.style.display = 'none';
    filesPreview.style.display = 'block';
    console.log('   Showing files preview');

    // Update counts
    const totalSize = currentFiles.reduce((sum, f) => sum + f.size, 0);
    filesCount.textContent = `${currentFiles.length} file${currentFiles.length > 1 ? 's' : ''}`;
    filesTotalSize.textContent = `(${formatFileSize(totalSize)})`;

    // Build files list
    filesList.innerHTML = currentFiles.map((file, index) => `
        <div class="file-item" style="display: flex; align-items: center; gap: 0.75rem; padding: 0.75rem; background: rgba(255,255,255,0.03); border-radius: 8px; margin-bottom: 0.5rem;">
            <span class="file-type-icon" style="font-size: 1.5rem;">${getFileIcon(file.name)}</span>
            <div style="flex: 1; min-width: 0;">
                <div style="font-weight: 500; color: var(--text-primary); white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">${escapeHtml(file.name)}</div>
                <div style="font-size: 0.8rem; color: var(--text-muted);">${formatFileSize(file.size)} • ${getFileTypeLabel(file.name)}</div>
            </div>
            <button class="btn-icon" onclick="removeFile(${index})" style="color: var(--text-muted); opacity: 0.7;" title="Remove file">✕</button>
        </div>
    `).join('');

    console.log('   Files list updated');
}

function getFileIcon(filename) {
    const ext = filename.split('.').pop().toLowerCase();
    const iconMap = {
        // Documents
        'pdf': '📕', 'doc': '📘', 'docx': '📘', 'txt': '📝', 'md': '📄', 'rtf': '📃',
        // Spreadsheets
        'xlsx': '📊', 'xls': '📊', 'csv': '📈', 'tsv': '📈',
        // Data
        'json': '🔧', 'xml': '🏷️', 'yaml': '⚙️', 'yml': '⚙️',
        // Images
        'jpg': '🖼️', 'jpeg': '🖼️', 'png': '🖼️', 'gif': '🎞️', 'bmp': '🖼️', 'tiff': '🖼️', 'webp': '🖼️',
        // Archives
        'zip': '📦', 'rar': '📦', '7z': '📦', 'tar': '📦', 'gz': '📦',
        // Presentations
        'pptx': '📽️', 'ppt': '📽️',
        // Email
        'eml': '📧', 'msg': '📧',
        // HTML
        'html': '🌐', 'htm': '🌐',
    };
    return iconMap[ext] || '📄';
}

function getFileTypeLabel(filename) {
    const ext = filename.split('.').pop().toLowerCase();
    const labelMap = {
        'pdf': 'PDF Document', 'doc': 'Word Doc', 'docx': 'Word Document',
        'txt': 'Text File', 'md': 'Markdown', 'rtf': 'Rich Text',
        'xlsx': 'Excel Spreadsheet', 'xls': 'Excel File', 'csv': 'CSV Data', 'tsv': 'TSV Data',
        'json': 'JSON Data', 'xml': 'XML Data', 'yaml': 'YAML Config', 'yml': 'YAML Config',
        'jpg': 'Image (OCR)', 'jpeg': 'Image (OCR)', 'png': 'Image (OCR)',
        'gif': 'Image', 'bmp': 'Image', 'tiff': 'Image', 'webp': 'Image',
        'zip': 'Archive', 'rar': 'Archive', '7z': 'Archive',
        'pptx': 'PowerPoint', 'ppt': 'PowerPoint',
        'eml': 'Email', 'msg': 'Email',
        'html': 'Web Page', 'htm': 'Web Page',
    };
    return labelMap[ext] || ext.toUpperCase();
}

function removeFile(index) {
    currentFiles.splice(index, 1);
    updateFilesPreview();

    if (currentFiles.length === 0) {
        document.getElementById('generateBtn').disabled = true;
        const promptRecommendations = document.getElementById('promptRecommendations');
        if (promptRecommendations) {
            promptRecommendations.style.display = 'none';
        }
    }
}

function clearAllFiles() {
    currentFiles = [];
    currentSessionId = null; // Clear cached session
    updateFilesPreview();
    document.getElementById('fileInput').value = '';

    // Reset Generate button
    const generateBtn = document.getElementById('generateBtn');
    generateBtn.disabled = true;
    generateBtn.innerHTML = '<span class="btn-icon">🚀</span> Generate Investment Teaser';

    // Clear recommendation timeout
    if (window.promptRecommendationTimeout) {
        clearTimeout(window.promptRecommendationTimeout);
    }

    // Hide prompt recommendations
    const promptRecommendations = document.getElementById('promptRecommendations');
    if (promptRecommendations) {
        promptRecommendations.style.display = 'none';
    }

    // Clear data insights summary
    const dataInsightsSummary = document.getElementById('dataInsightsSummary');
    if (dataInsightsSummary) {
        dataInsightsSummary.innerHTML = '';
    }

    // Clear prompts list
    const promptsList = document.getElementById('promptsList');
    if (promptsList) {
        promptsList.innerHTML = '';
    }

    // Hide analysis
    const filesAnalysis = document.getElementById('filesAnalysis');
    if (filesAnalysis) {
        filesAnalysis.style.display = 'none';
    }
}

function addMoreFiles() {
    document.getElementById('fileInput').click();
}

// Legacy single file functions for backwards compatibility
function handleFile(file) {
    handleMultipleFiles([file]);
}

function clearFile() {
    clearAllFiles();
}

// ============================================
// AI Prompt Recommendations - Now integrated into uploadAndCacheFiles()
// ============================================

// Legacy function - now redirects to uploadAndCacheFiles
async function fetchPromptRecommendations(files) {
    return uploadAndCacheFiles(files);
}

function showDataInsightsSummary(insights) {
    // Remove existing summary first
    const existingSummary = document.querySelector('.data-insights-summary');
    if (existingSummary) {
        existingSummary.remove();
    }

    const summaryContainer = document.getElementById('dataInsightsSummary');
    if (!insights || !summaryContainer) return;

    // Create insights summary
    const themes = insights.detected_themes || [];
    const entities = insights.all_entities || [];
    const fileTypes = insights.file_types || [];

    if (themes.length > 0 || entities.length > 0) {
        summaryContainer.innerHTML = `
            <div class="data-insights-summary" style="margin-bottom: 1rem; padding: 0.75rem; background: rgba(255, 107, 138, 0.1); border-radius: 8px; border-left: 3px solid var(--accent-pink);">
                <div style="font-size: 0.75rem; text-transform: uppercase; color: var(--accent-pink); margin-bottom: 0.5rem; font-weight: 600;">
                    📊 Data Insights from ${insights.total_files || 1} file(s)
                    ${fileTypes.length > 0 ? `<span style="opacity: 0.7; font-weight: 400;"> (${fileTypes.join(', ')})</span>` : ''}
                </div>
                ${themes.length > 0 ? `
                    <div style="display: flex; flex-wrap: wrap; gap: 0.4rem; margin-bottom: 0.5rem;">
                        ${themes.map(t => `<span class="insight-tag" style="font-size: 0.7rem; padding: 0.2rem 0.5rem; background: rgba(0, 188, 212, 0.2); border-radius: 4px; color: var(--accent-cyan);">${t.replace(/_/g, ' ')}</span>`).join('')}
                    </div>
                ` : ''}
                ${entities.length > 0 ? `
                    <div style="font-size: 0.8rem; color: var(--text-muted);">
                        <strong>Key entities:</strong> ${entities.slice(0, 8).join(', ')}${entities.length > 8 ? ` (+${entities.length - 8} more)` : ''}
                    </div>
                ` : ''}
                ${insights.total_tables > 0 ? `
                    <div style="font-size: 0.75rem; color: var(--text-muted); margin-top: 0.25rem;">
                        📋 ${insights.total_tables} table(s) extracted • ${(insights.total_text_chars / 1000).toFixed(1)}k chars analyzed
                    </div>
                ` : ''}
            </div>
        `;
    }
}

function refreshRecommendations() {
    if (currentFiles.length === 0) {
        showNotification('No files to analyze', 'warning');
        return;
    }

    // Clear existing insights summary
    const summaryContainer = document.getElementById('dataInsightsSummary');
    if (summaryContainer) {
        summaryContainer.innerHTML = '';
    }

    // Clear session to force re-upload
    currentSessionId = null;

    showNotification('Re-uploading and analyzing all files...', 'info');
    uploadAndCacheFiles(currentFiles);
}

function renderPromptSuggestions(prompts, container, insights = null) {
    container.innerHTML = prompts.map((p, index) => `
        <div class="prompt-suggestion" onclick="usePromptSuggestion(${index})" data-prompt="${escapeHtml(p.prompt)}">
            <span class="prompt-category-badge ${p.category}">${p.category}</span>
            <div class="prompt-suggestion-content">
                <div class="prompt-suggestion-text">${escapeHtml(p.prompt)}</div>
                <div class="prompt-suggestion-reason">
                    ${escapeHtml(p.reason)}
                    ${p.data_source ? `<span class="data-source-tag" style="margin-left: 0.5rem; font-size: 0.7rem; opacity: 0.7;">📁 ${escapeHtml(p.data_source)}</span>` : ''}
                </div>
            </div>
            <span class="prompt-suggestion-use">Use →</span>
        </div>
    `).join('');
}

function usePromptSuggestion(index) {
    const suggestions = document.querySelectorAll('.prompt-suggestion');
    if (suggestions[index]) {
        const prompt = suggestions[index].getAttribute('data-prompt');
        const textarea = document.getElementById('customAnalysisPrompt');

        if (textarea && prompt) {
            textarea.value = prompt;
            textarea.focus();

            // Visual feedback
            suggestions[index].style.background = 'rgba(0, 188, 212, 0.2)';
            suggestions[index].style.borderColor = 'var(--accent-cyan)';

            // Scroll to the textarea
            textarea.scrollIntoView({ behavior: 'smooth', block: 'center' });

            // Animate the textarea
            textarea.style.transition = 'box-shadow 0.3s ease';
            textarea.style.boxShadow = '0 0 0 3px rgba(0, 188, 212, 0.4)';
            setTimeout(() => {
                textarea.style.boxShadow = '';
            }, 1500);

            showNotification('Prompt added to Analysis Focus', 'success');
        }
    }
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function formatFileSize(bytes) {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
}

// ============================================
// File Analysis (Preview extraction before generation)
// ============================================

async function analyzeFiles() {
    if (currentFiles.length === 0) {
        showNotification('No files to analyze', 'warning');
        return;
    }

    const filesAnalysis = document.getElementById('filesAnalysis');
    const analysisLoading = document.getElementById('analysisLoading');
    const analysisResults = document.getElementById('analysisResults');

    // Show loading
    filesAnalysis.style.display = 'block';
    analysisLoading.style.display = 'flex';
    analysisResults.style.display = 'none';

    try {
        const formData = new FormData();
        currentFiles.forEach(file => {
            formData.append('files', file);
        });

        const response = await fetch(`${API_BASE}/api/v1/analyze-files`, {
            method: 'POST',
            body: formData
        });

        if (!response.ok) {
            throw new Error('Analysis failed');
        }

        const data = await response.json();

        // Hide loading, show results
        analysisLoading.style.display = 'none';
        analysisResults.style.display = 'block';

        // Render analysis results
        analysisResults.innerHTML = data.results.map(r => `
            <div style="margin-bottom: 1rem; padding: 0.75rem; background: rgba(255,255,255,0.03); border-radius: 8px;">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.5rem;">
                    <strong style="color: var(--text-primary);">${escapeHtml(r.filename)}</strong>
                    <span style="color: ${r.confidence_score > 0.7 ? '#4CAF50' : r.confidence_score > 0.4 ? '#ff9800' : '#f44336'};">
                        ${(r.confidence_score * 100).toFixed(0)}% confidence
                    </span>
                </div>
                <div style="font-size: 0.85rem; color: var(--text-muted);">
                    <span>📋 ${r.file_type}</span>
                    <span style="margin-left: 1rem;">📊 ${r.tables_found} tables</span>
                    <span style="margin-left: 1rem;">📝 ${(r.text_length / 1000).toFixed(1)}k chars</span>
                </div>
                ${r.ai_summary ? `<div style="margin-top: 0.5rem; font-size: 0.85rem; color: var(--text-secondary); font-style: italic;">"${escapeHtml(r.ai_summary.substring(0, 150))}${r.ai_summary.length > 150 ? '...' : ''}"</div>` : ''}
                ${r.errors.length > 0 ? `<div style="margin-top: 0.5rem; color: var(--accent-pink); font-size: 0.8rem;">⚠️ ${r.errors.join(', ')}</div>` : ''}
            </div>
        `).join('');

        showNotification(`Analyzed ${data.files_analyzed} files successfully`, 'success');

    } catch (error) {
        console.error('Analysis error:', error);
        analysisLoading.style.display = 'none';
        analysisResults.style.display = 'block';
        analysisResults.innerHTML = `<div style="color: var(--accent-pink);">❌ Analysis failed: ${error.message}</div>`;
    }
}

// ============================================
// Generation (Multi-file support)
// ============================================

async function startGeneration() {
    if (currentFiles.length === 0) {
        showNotification('Please upload company data files first.', 'warning');
        return;
    }

    const generateBtn = document.getElementById('generateBtn');

    // CRITICAL FIX: Wait for file caching to complete before generating
    if (window.isUploadingFiles) {
        showNotification('Files are still being processed. Please wait a moment...', 'info');
        generateBtn.innerHTML = '<span class="btn-icon">⏳</span> Waiting for cache...';
        // Wait for upload to complete (max 30 seconds)
        let waitCount = 0;
        while (window.isUploadingFiles && waitCount < 60) {
            await new Promise(resolve => setTimeout(resolve, 500));
            waitCount++;
        }
        if (window.isUploadingFiles) {
            showNotification('File caching timed out. Proceeding with direct upload...', 'warning');
        }
    }

    generateBtn.classList.add('loading');
    generateBtn.disabled = true;

    // Gather configuration
    const formData = new FormData();

    // SMART FILE HANDLING: Use cached session if available, otherwise upload files
    if (currentSessionId) {
        // Use cached files from recommendation - NO RE-UPLOAD NEEDED!
        formData.append('session_id', currentSessionId);
        console.log(`📁 Using cached files from session: ${currentSessionId}`);
    } else {
        // Fallback: Re-read files from the input element (NOT from currentFiles array)
        // This ensures fresh file handles that can be read
        const fileInput = document.getElementById('fileInput');
        if (fileInput && fileInput.files && fileInput.files.length > 0) {
            Array.from(fileInput.files).forEach(file => {
                formData.append('files', file);
            });
            console.log(`📁 Uploading ${fileInput.files.length} files from input element`);
        } else {
            // Last resort: try currentFiles (may fail if already read)
            currentFiles.forEach(file => {
                formData.append('files', file);
            });
            console.log(`📁 Uploading ${currentFiles.length} files from memory (fallback)`);
        }
    }

    // Use first filename as company name if not specified
    const companyNameInput = currentFiles[0].name.replace(/\.[^/.]+$/, '').replace(/[-_]/g, ' ');
    formData.append('company_name', companyNameInput);
    formData.append('sector_hint', document.getElementById('sectorHint').value);

    // NEW: Custom analysis prompt - this is the PRIMARY focus
    const customAnalysisPrompt = document.getElementById('customAnalysisPrompt')?.value?.trim();
    if (customAnalysisPrompt) {
        formData.append('custom_prompt', customAnalysisPrompt);
    }

    // NEW: Analysis depth
    const analysisDepth = document.getElementById('analysisDepth')?.value || 'thorough';
    formData.append('analysis_depth', analysisDepth);

    // NEW: Focus areas (checkboxes)
    const focusAreaChecks = document.querySelectorAll('.focus-area-check:checked');
    const focusAreas = Array.from(focusAreaChecks).map(cb => cb.value);
    if (focusAreas.length > 0) {
        formData.append('focus_areas', JSON.stringify(focusAreas));
    }

    // Additional research prompts
    const customPrompts = document.getElementById('customPrompts').value;
    if (customPrompts) {
        formData.append('web_prompts', JSON.stringify(customPrompts.split('\n').filter(p => p.trim())));
    }

    // Enable AI parsing
    formData.append('use_ai_parsing', 'true');

    // Log analysis mode for user feedback
    const analysisMode = customAnalysisPrompt ? 'PROMPT-FOCUSED' : 'EXHAUSTIVE MINING';
    console.log(`🎯 Starting ${analysisMode} analysis (depth: ${analysisDepth})`);
    console.log(`📁 Processing ${currentFiles.length} files${currentSessionId ? ' (from cache)' : ''}`);
    if (focusAreas.length > 0) {
        console.log(`📊 Focus areas: ${focusAreas.join(', ')}`);
    }

    try {
        // Use multi-file endpoint
        const endpoint = '/api/v1/generate-multi';

        const response = await fetch(`${API_BASE}${endpoint}`, {
            method: 'POST',
            body: formData
        });

        if (!response.ok) {
            // Try to get detailed error message from response
            let errorDetail = `HTTP ${response.status}: ${response.statusText}`;
            try {
                const errorData = await response.json();
                if (errorData.detail) {
                    errorDetail = errorData.detail;

                    // Special handling for session expiry
                    if (errorDetail.includes('expired') || errorDetail.includes('Session')) {
                        showNotification('Session expired. Please re-upload your files.', 'warning');
                        clearAllFiles();
                        generateBtn.classList.remove('loading');
                        generateBtn.disabled = true;
                        return;
                    }
                }
            } catch (e) { }
            throw new Error(errorDetail);
        }

        const data = await response.json();
        currentJobId = data.job_id;

        // Show progress section
        showProgressSection();

        // Update progress stage with analysis mode and file count
        const stageEl = document.getElementById('progressStage');
        if (stageEl) {
            stageEl.textContent = `${analysisMode}: Processing ${currentFiles.length} file(s)...`;
        }

        // Connect WebSocket for progress
        connectProgressWebSocket(currentJobId);

        // Also poll for status (fallback)
        pollJobStatus(currentJobId);

    } catch (error) {
        console.error('Generation failed:', error);

        // Check if error suggests re-uploading
        const errorMsg = error.message || '';
        if (errorMsg.includes('empty') || errorMsg.includes('re-upload') || errorMsg.includes('No files')) {
            showNotification('File upload issue. Please clear and re-upload your files.', 'error');
        } else {
            showNotification('Failed to start generation: ' + error.message, 'error');
        }

        generateBtn.classList.remove('loading');
        generateBtn.disabled = false;
    }
}

// ============================================
// Progress Tracking
// ============================================

function showProgressSection() {
    document.getElementById('uploadSection').style.display = 'none';
    document.getElementById('configSection').style.display = 'none';
    document.getElementById('generateBtn').style.display = 'none';
    document.getElementById('progressSection').style.display = 'block';

    // Start timer
    startTime = Date.now();
    timerInterval = setInterval(updateTimer, 1000);

    // Clear log
    document.getElementById('progressLog').innerHTML = `
        <div class="log-entry">
            <span class="log-time">00:00</span>
            <span class="log-message">Starting pipeline...</span>
        </div>
    `;
}

function updateTimer() {
    const elapsed = Math.floor((Date.now() - startTime) / 1000);
    const minutes = Math.floor(elapsed / 60);
    const seconds = elapsed % 60;
    document.getElementById('elapsedTime').textContent =
        `${minutes}:${seconds.toString().padStart(2, '0')}`;
}

function connectProgressWebSocket(jobId) {
    try {
        progressWebSocket = new WebSocket(`${WS_BASE}/ws/progress/${jobId}`);

        progressWebSocket.onopen = () => {
            console.log('WebSocket connected');
            addLogEntry('Connected to progress stream');
        };

        progressWebSocket.onmessage = (event) => {
            const data = JSON.parse(event.data);
            updateProgress(data);
        };

        progressWebSocket.onerror = (error) => {
            console.error('WebSocket error:', error);
        };

        progressWebSocket.onclose = () => {
            console.log('WebSocket closed');
        };
    } catch (error) {
        console.error('WebSocket connection failed:', error);
    }
}

async function pollJobStatus(jobId) {
    const poll = async () => {
        try {
            const response = await fetch(`${API_BASE}/api/v1/status/${jobId}`);
            const data = await response.json();

            updateProgress(data);

            if (data.status === 'completed') {
                showResult(data);
            } else if (data.status === 'failed') {
                showError(data.error || 'Generation failed');
            } else {
                // Continue polling
                setTimeout(poll, 2000);
            }
        } catch (error) {
            console.error('Status poll failed:', error);
            setTimeout(poll, 3000);
        }
    };

    poll();
}

function updateProgress(data) {
    const progress = data.progress || 0;
    const stage = data.stage || 'Processing...';

    // Update progress bar
    document.querySelector('.progress-fill').style.width = `${progress}%`;
    document.getElementById('progressPercent').textContent = `${Math.round(progress)}%`;

    // Update stages
    updateStages(progress);

    // 🔮 Update data flow visualization
    updateDataFlowVisualization(progress, stage);

    // Add log entry
    if (stage) {
        addLogEntry(stage);
    }

    // Handle completion
    if (data.status === 'completed') {
        clearInterval(timerInterval);
        if (progressWebSocket) progressWebSocket.close();
        showResult(data);
    } else if (data.status === 'failed') {
        clearInterval(timerInterval);
        if (progressWebSocket) progressWebSocket.close();
        showError(data.error);
    }
}

/**
 * 🔮 Update the creative data flow visualization based on progress
 * Shows the philosophical journey of data from private + public → unified output
 */
function updateDataFlowVisualization(progress, stage) {
    // Update the professional state machine with real-time data
    updateStateMachine(progress, stage);

    // Check if we should show suggestion dashboard (after data ingestion ~30%)
    checkSuggestionDashboard(progress, stage);
}

/**
 * Professional State Machine Controller
 * Shows exact data being processed in real-time
 */
function updateStateMachine(progress, stage) {
    const stageLower = (stage || '').toLowerCase();

    // Determine current state
    let currentState = 'private';
    if (stageLower.includes('📊') || stageLower.includes('ppt') || stageLower.includes('complete') || stageLower.includes('citation') || progress >= 85) {
        currentState = 'output';
    } else if (stageLower.includes('🧠') || stageLower.includes('janus') || stageLower.includes('generat') || stageLower.includes('content') || stageLower.includes('gpu') || progress >= 65) {
        currentState = 'ai';
    } else if (stageLower.includes('🔮') || stageLower.includes('fusion') || stageLower.includes('merg') || progress >= 45) {
        currentState = 'fusion';
    } else if (stageLower.includes('🌐') || stageLower.includes('public') || stageLower.includes('market') || stageLower.includes('web research') || progress >= 25) {
        currentState = 'public';
    }

    // Update pipeline status
    const pipelineStatus = document.getElementById('pipelineStatus');
    if (pipelineStatus) {
        if (progress >= 100) {
            pipelineStatus.textContent = 'COMPLETED';
            pipelineStatus.className = 'pipeline-status';
        } else {
            pipelineStatus.textContent = 'PROCESSING';
            pipelineStatus.className = 'pipeline-status active';
        }
    }

    // State mapping
    const states = ['private', 'public', 'fusion', 'ai', 'output'];
    const stateElements = {
        'private': 'statePrivate',
        'public': 'statePublic',
        'fusion': 'stateFusion',
        'ai': 'stateAI',
        'output': 'stateOutput'
    };

    const currentIndex = states.indexOf(currentState);

    // Update each state node
    states.forEach((state, index) => {
        const element = document.getElementById(stateElements[state]);
        if (element) {
            if (index < currentIndex) {
                element.setAttribute('data-state', 'completed');
            } else if (index === currentIndex) {
                element.setAttribute('data-state', 'active');
            } else {
                element.setAttribute('data-state', 'pending');
            }
        }
    });

    // Update flow lines
    for (let i = 1; i <= 4; i++) {
        const flowLine = document.getElementById(`flowLine${i}`);
        if (flowLine) {
            if (i <= currentIndex) {
                flowLine.className = 'flow-line completed';
            } else if (i === currentIndex + 1) {
                flowLine.className = 'flow-line active';
            } else {
                flowLine.className = 'flow-line';
            }
        }
    }

    // Update operation text
    const operationText = document.getElementById('operationText');
    if (operationText && stage) {
        operationText.textContent = stage.replace(/[🔒🌐🔮🧠📊]/g, '').trim();
    }

    // Stream real-time data to appropriate state
    streamDataToState(currentState, stage);
}

/**
 * Stream data items to the appropriate state panel
 */
function streamDataToState(state, stage) {
    const streamElements = {
        'private': 'streamPrivate',
        'public': 'streamPublic',
        'fusion': 'streamFusion',
        'ai': 'streamAI',
        'output': 'streamOutput'
    };

    const streamEl = document.getElementById(streamElements[state]);
    if (!streamEl) return;

    // Extract meaningful info from stage text
    const stageLower = (stage || '').toLowerCase();
    let streamItem = null;

    if (state === 'private') {
        if (stageLower.includes('extract')) {
            streamItem = { text: '↳ Extracting document structure...', class: 'highlight' };
        } else if (stageLower.includes('pars')) {
            streamItem = { text: '↳ Parsing file contents...', class: '' };
        } else if (stageLower.includes('file')) {
            streamItem = { text: '↳ Processing uploaded files...', class: '' };
        } else if (stageLower.includes('data')) {
            streamItem = { text: '↳ Mining financial data points...', class: 'data' };
        }

        // Update stats
        const fileCount = document.getElementById('privateFileCount');
        if (fileCount && currentFiles.length > 0) {
            fileCount.textContent = `${currentFiles.length} file${currentFiles.length > 1 ? 's' : ''}`;
        }
    } else if (state === 'public') {
        if (stageLower.includes('news') || stageLower.includes('web')) {
            streamItem = { text: '↳ Scraping market news...', class: 'highlight' };
        } else if (stageLower.includes('stock')) {
            streamItem = { text: '↳ Fetching stock data...', class: 'data' };
        } else if (stageLower.includes('market')) {
            streamItem = { text: '↳ Aggregating market intel...', class: '' };
        } else if (stageLower.includes('intel')) {
            streamItem = { text: '↳ Processing market intelligence...', class: '' };
        }
    } else if (state === 'fusion') {
        if (stageLower.includes('merg')) {
            streamItem = { text: '↳ Merging data sources...', class: 'highlight' };
        } else if (stageLower.includes('fusion')) {
            streamItem = { text: '↳ Creating unified profile...', class: '' };
        } else if (stageLower.includes('integrat')) {
            streamItem = { text: '↳ Integrating insights...', class: 'data' };
        }
    } else if (state === 'ai') {
        if (stageLower.includes('generat')) {
            streamItem = { text: '↳ Generating narrative...', class: 'highlight' };
        } else if (stageLower.includes('janus')) {
            streamItem = { text: '↳ Janus Pro 7B processing...', class: '' };
        } else if (stageLower.includes('content')) {
            streamItem = { text: '↳ Synthesizing content...', class: 'data' };
        } else if (stageLower.includes('gpu')) {
            streamItem = { text: '↳ GPU acceleration active...', class: 'success' };
        }
    } else if (state === 'output') {
        if (stageLower.includes('image')) {
            streamItem = { text: '↳ Sourcing images...', class: '' };
        } else if (stageLower.includes('slide')) {
            streamItem = { text: '↳ Building slides...', class: 'highlight' };
        } else if (stageLower.includes('ppt')) {
            streamItem = { text: '↳ Generating PPTX...', class: 'data' };
        } else if (stageLower.includes('citation')) {
            streamItem = { text: '↳ Creating citations...', class: '' };
        } else if (stageLower.includes('complete')) {
            streamItem = { text: '✓ Generation complete', class: 'success' };
        }
    }

    // Add stream item if we have one
    if (streamItem) {
        // Remove placeholder if present
        const placeholder = streamEl.querySelector('.stream-placeholder');
        if (placeholder) {
            placeholder.remove();
        }

        // Avoid duplicates
        const existingItems = streamEl.querySelectorAll('.stream-item');
        const lastItem = existingItems[existingItems.length - 1];
        if (lastItem && lastItem.textContent === streamItem.text) {
            return;
        }

        // Add new item
        const itemEl = document.createElement('div');
        itemEl.className = `stream-item ${streamItem.class}`;
        itemEl.textContent = streamItem.text;
        streamEl.appendChild(itemEl);

        // Keep only last 5 items
        while (streamEl.children.length > 5) {
            streamEl.removeChild(streamEl.firstChild);
        }

        // Auto-scroll
        streamEl.scrollTop = streamEl.scrollHeight;
    }
}

/**
 * Suggestion Dashboard Controller
 */
let suggestionShown = false;
let suggestionCountdownInterval = null;
let pipelinePaused = false;
let userSuggestion = '';

function checkSuggestionDashboard(progress, stage) {
    // Show dashboard after data ingestion completes (around 35-40%)
    if (progress >= 35 && progress < 45 && !suggestionShown && !pipelinePaused) {
        showSuggestionDashboard();
    }
}

function showSuggestionDashboard() {
    suggestionShown = true;
    pipelinePaused = true;

    const dashboard = document.getElementById('suggestionDashboard');
    if (!dashboard) return;

    dashboard.style.display = 'block';

    // Update data summary
    updateDataSummary();

    // Start countdown
    let countdown = 30;
    const countdownEl = document.getElementById('suggestionCountdown');

    suggestionCountdownInterval = setInterval(() => {
        countdown--;
        if (countdownEl) countdownEl.textContent = countdown;

        if (countdown <= 0) {
            skipSuggestion();
        }
    }, 1000);
}

function updateDataSummary() {
    // Update summary with actual data
    const summaryPrivate = document.getElementById('summaryPrivate');
    const summaryPublic = document.getElementById('summaryPublic');
    const summaryEntities = document.getElementById('summaryEntities');

    if (summaryPrivate && currentFiles.length > 0) {
        const totalSize = currentFiles.reduce((sum, f) => sum + (f.size || 0), 0);
        summaryPrivate.textContent = `${currentFiles.length} files (${formatFileSize(totalSize)})`;
    }

    if (summaryPublic) {
        summaryPublic.textContent = 'Active';
    }

    if (summaryEntities) {
        summaryEntities.textContent = 'Processing...';
    }
}

function applySuggestionHint(hint) {
    const textarea = document.getElementById('midPipelineSuggestion');
    if (textarea) {
        const current = textarea.value.trim();
        if (current) {
            textarea.value = current + ', ' + hint;
        } else {
            textarea.value = 'Focus on: ' + hint;
        }
        textarea.focus();
    }
}

function skipSuggestion() {
    clearInterval(suggestionCountdownInterval);
    hideSuggestionDashboard();
    pipelinePaused = false;
    continuePipeline();
}

function applySuggestion() {
    clearInterval(suggestionCountdownInterval);

    const textarea = document.getElementById('midPipelineSuggestion');
    userSuggestion = textarea ? textarea.value.trim() : '';

    if (userSuggestion) {
        // Send suggestion to backend - this triggers DEEP WEB SEARCH
        sendSuggestionToBackend(userSuggestion);
        addLogEntry(`🌐 DEEP WEB SEARCH triggered: "${userSuggestion.substring(0, 50)}..."`);
        addLogEntry(`🔍 Pipeline will now search for targeted information...`);
        showNotification('🌐 Deep web research started for your focus!', 'success');
    }

    hideSuggestionDashboard();
    pipelinePaused = false;
    continuePipeline();
}

function hideSuggestionDashboard() {
    const dashboard = document.getElementById('suggestionDashboard');
    if (dashboard) {
        dashboard.style.display = 'none';
    }
}

async function sendSuggestionToBackend(suggestion) {
    if (!currentJobId) return;

    try {
        const response = await fetch(`${API_BASE}/api/v1/job/${currentJobId}/suggestion`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ suggestion: suggestion })
        });

        if (response.ok) {
            const data = await response.json();
            if (data.deep_web_search) {
                console.log('✅ Deep web search activated on server');
            }
        }
    } catch (e) {
        console.log('Suggestion endpoint not available, using local storage');
        // Store in memory for generation to pick up
        window.pendingSuggestion = suggestion;
    }
}

function continuePipeline() {
    // Pipeline continues automatically via WebSocket
    // The backend will pick up from where it paused
    console.log('Pipeline continuing...');
}

function formatFileSize(bytes) {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
}

function updateStages(progress) {
    const stages = [
        { id: 'stage-1', threshold: 10 },
        { id: 'stage-2', threshold: 30 },
        { id: 'stage-3', threshold: 50 },
        { id: 'stage-4', threshold: 70 },
        { id: 'stage-5', threshold: 90 }
    ];

    stages.forEach(stage => {
        const el = document.getElementById(stage.id);
        el.classList.remove('active', 'completed');

        if (progress >= stage.threshold + 15) {
            el.classList.add('completed');
        } else if (progress >= stage.threshold) {
            el.classList.add('active');
        }
    });
}

function addLogEntry(message) {
    const log = document.getElementById('progressLog');
    const elapsed = Math.floor((Date.now() - startTime) / 1000);
    const timeStr = `${Math.floor(elapsed / 60)}:${(elapsed % 60).toString().padStart(2, '0')}`;

    // TERMINAL-LIKE STYLING based on message type
    let entryClass = 'log-entry';
    let icon = '';

    // Detect message type for styling
    const msgLower = message.toLowerCase();
    if (message.includes('[TERMINAL]') || message.includes('[DATA]')) {
        entryClass += ' log-data';
        icon = '📁';
    } else if (message.includes('[AI]') || message.includes('[GPU]') || message.includes('🧠')) {
        entryClass += ' log-ai';
        icon = '🤖';
    } else if (message.includes('[WEB]') || message.includes('[SEARCH]') || message.includes('[LIVE]') || message.includes('🌐')) {
        entryClass += ' log-web';
        icon = '🌐';
    } else if (message.includes('[RESULT]') || message.includes('✓') || message.includes('✅')) {
        entryClass += ' log-success';
        icon = '✓';
    } else if (message.includes('[PPT]') || message.includes('[BUILD]') || message.includes('[SLIDE]')) {
        entryClass += ' log-ppt';
        icon = '📊';
    } else if (message.includes('[IMAGES]') || message.includes('[IMG]') || message.includes('🖼️')) {
        entryClass += ' log-images';
        icon = '🖼️';
    } else if (message.includes('[FETCH]') || message.includes('[SOURCES]')) {
        entryClass += ' log-fetch';
        icon = '📄';
    } else if (message.includes('[COMPLETE]') || message.includes('🎉')) {
        entryClass += ' log-complete';
        icon = '🎉';
    } else if (message.includes('[DYNAMIC]') || message.includes('[CONFIG]')) {
        entryClass += ' log-config';
        icon = '⚙️';
    }

    // Clean up message for display (remove redundant prefixes)
    let displayMessage = message
        .replace(/\[(TERMINAL|DATA|AI|GPU|WEB|SEARCH|LIVE|RESULT|PPT|BUILD|SLIDE|IMAGES|IMG|FETCH|SOURCES|COMPLETE|DYNAMIC|CONFIG|VALIDATION|CONFIDENCE|RESEARCH|ENTITIES|FINANCIALS|PARSING|BLIND|ALLOCATION|FOCUS|PARALLEL|BATCH|CONTENT|SAVED|CITATION)\]/g, '')
        .replace(/\[(DEEP|MARKET|DONE|QUALITY)\]/g, '')
        .replace(/#\d+/g, '')
        .trim();

    const entry = document.createElement('div');
    entry.className = entryClass;
    entry.innerHTML = `
        <span class="log-time">${timeStr}</span>
        <span class="log-icon">${icon}</span>
        <span class="log-message">${displayMessage}</span>
    `;

    log.appendChild(entry);

    // Keep only last 100 entries to prevent memory issues
    while (log.children.length > 100) {
        log.removeChild(log.firstChild);
    }

    log.scrollTop = log.scrollHeight;
}

// ============================================
// Results
// ============================================

function showResult(data) {
    document.getElementById('progressSection').style.display = 'none';
    document.getElementById('resultSection').style.display = 'block';

    const result = data.result || {};

    // Update result display
    document.getElementById('resultCodename').textContent = result.codename || 'Project ' + currentJobId.toUpperCase();
    document.getElementById('resultSector').textContent = result.sector || 'Industry';
    document.getElementById('resultSlides').textContent = '...';
    document.getElementById('resultImages').textContent = '...';
    document.getElementById('resultTime').textContent = `${Math.round(result.processing_time || 0)}s`;

    // Fetch accurate counts from the slides API (not web-fetched count)
    fetchAccurateSlideCounts(currentJobId);

    // Setup download buttons
    document.getElementById('downloadPptBtn').onclick = () => downloadPPT(currentJobId);
    document.getElementById('downloadCitationBtn').onclick = () => downloadCitation(currentJobId);

    // Cleanup old preview buttons if any
    const existingPreviewBtn = document.getElementById('previewCitationBtn');
    if (existingPreviewBtn) existingPreviewBtn.remove();
    const existingSlideBtn = document.getElementById('previewSlidesBtn');
    if (existingSlideBtn) existingSlideBtn.remove();

    // Add Preview Buttons (Dynamically)
    const actions = document.querySelector('.result-actions');

    // Slide Preview Button
    if (!document.getElementById('previewSlidesBtn')) {
        const slidePreviewBtn = document.createElement('button');
        slidePreviewBtn.id = 'previewSlidesBtn';
        slidePreviewBtn.className = 'btn btn-primary';
        slidePreviewBtn.innerHTML = '<span>📑 Preview Slides</span>';
        slidePreviewBtn.onclick = () => openSlidePreviewModal(currentJobId);
        const resetBtn = actions.lastElementChild;
        actions.insertBefore(slidePreviewBtn, resetBtn);
    }

    // Citation Preview Button
    if (!document.getElementById('previewCitationBtn')) {
        const previewBtn = document.createElement('button');
        previewBtn.id = 'previewCitationBtn';
        previewBtn.className = 'btn btn-secondary';
        previewBtn.innerHTML = '<span>👁️ Preview Citations</span>';
        previewBtn.onclick = () => previewCitation(currentJobId);
        const resetBtn = actions.lastElementChild;
        actions.insertBefore(previewBtn, resetBtn);
    }

    // Load slide preview carousel
    loadSlidePreviewCarousel(currentJobId);
}

function showError(error) {
    document.getElementById('progressSection').style.display = 'none';
    showNotification('Generation failed: ' + error, 'error');
    resetApp();
}

async function downloadPPT(jobId) {
    try {
        const response = await fetch(`${API_BASE}/api/v1/download/${jobId}`);
        if (!response.ok) throw new Error('Download failed');

        const blob = await response.blob();
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `investment_teaser_${jobId}.pptx`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);

        showNotification('PPT downloaded successfully!', 'success');
    } catch (error) {
        showNotification('Download failed: ' + error.message, 'error');
    }
}

async function downloadCitation(jobId) {
    try {
        const response = await fetch(`${API_BASE}/api/v1/download/${jobId}/citation`);
        if (!response.ok) throw new Error('Download failed');

        const blob = await response.blob();
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `citations_${jobId}.docx`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);

        showNotification('Citations downloaded successfully!', 'success');
    } catch (error) {
        showNotification('Download failed: ' + error.message, 'error');
    }
}

// ============================================
// UI Helpers
// ============================================

function resetApp() {
    currentFiles = []; // Reset multi-file array
    currentSessionId = null; // Reset cached session
    currentJobId = null;

    if (timerInterval) clearInterval(timerInterval);
    if (progressWebSocket) progressWebSocket.close();

    // Reset UI
    document.getElementById('uploadSection').style.display = 'block';
    document.getElementById('configSection').style.display = 'block';
    document.getElementById('generateBtn').style.display = 'block';
    document.getElementById('progressSection').style.display = 'none';
    document.getElementById('resultSection').style.display = 'none';

    // Reset form - use clearAllFiles for multi-file support
    clearAllFiles();
    document.getElementById('sectorHint').value = '';
    document.getElementById('customPrompts').value = '';
    document.getElementById('companyUrl').value = '';

    // Reset NEW fields
    const customAnalysisPrompt = document.getElementById('customAnalysisPrompt');
    if (customAnalysisPrompt) customAnalysisPrompt.value = '';

    const analysisDepth = document.getElementById('analysisDepth');
    if (analysisDepth) analysisDepth.value = 'thorough';

    // Uncheck all focus area checkboxes
    document.querySelectorAll('.focus-area-check').forEach(cb => cb.checked = false);

    const generateBtn = document.getElementById('generateBtn');
    generateBtn.classList.remove('loading');
    generateBtn.disabled = true; // Disable until files are uploaded

    // Hide analysis section
    const filesAnalysis = document.getElementById('filesAnalysis');
    if (filesAnalysis) filesAnalysis.style.display = 'none';
}

function showNotification(message, type = 'info') {
    // Create notification element
    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        padding: 16px 24px;
        background: ${type === 'error' ? 'rgba(239, 68, 68, 0.9)' :
            type === 'success' ? 'rgba(34, 197, 94, 0.9)' :
                type === 'warning' ? 'rgba(245, 158, 11, 0.9)' :
                    'rgba(59, 130, 246, 0.9)'};
        color: white;
        border-radius: 8px;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.3);
        z-index: 1000;
        animation: slideInRight 0.3s ease, fadeOut 0.3s ease 3s forwards;
        font-weight: 500;
    `;
    notification.textContent = message;

    document.body.appendChild(notification);

    setTimeout(() => {
        notification.remove();
    }, 3500);
}

// Add CSS animation for notification
const style = document.createElement('style');
style.textContent = `
    @keyframes slideInRight {
        from {
            opacity: 0;
            transform: translateX(100px);
        }
        to {
            opacity: 1;
            transform: translateX(0);
        }
    }
    @keyframes fadeOut {
        to {
            opacity: 0;
            transform: translateY(-20px);
        }
    }
`;
document.head.appendChild(style);

// ============================================
// New Features (History, Tabs, Market, Preview)
// ============================================

function switchTab(tabId, btn) {
    document.getElementById('tab-generator').style.display = 'none';
    document.getElementById('tab-market').style.display = 'none';

    document.getElementById(`tab-${tabId}`).style.display = 'block';

    document.querySelectorAll('.nav-tab').forEach(b => b.classList.remove('active'));
    if (btn) btn.classList.add('active');

    if (tabId === 'market') {
        loadMarketIntelligence();
    }
}

function animateValue(obj, start, end, duration) {
    let startTimestamp = null;
    const step = (timestamp) => {
        if (!startTimestamp) startTimestamp = timestamp;
        const progress = Math.min((timestamp - startTimestamp) / duration, 1);
        obj.innerHTML = Math.floor(progress * (end - start) + start).toLocaleString();
        if (progress < 1) {
            window.requestAnimationFrame(step);
        }
    };
    window.requestAnimationFrame(step);
}

async function loadJobs() {
    const list = document.getElementById('historyList');
    if (!list) return;

    list.innerHTML = '<div style="padding:10px;color:rgba(255,255,255,0.5)">Loading history...</div>';

    try {
        // Add cache-busting to ensure fresh data
        const res = await fetch(`${API_BASE}/api/v1/jobs?_t=${Date.now()}`);
        const jobs = await res.json();

        list.innerHTML = '';
        if (jobs.length === 0) {
            list.innerHTML = '<div style="padding:10px;color:rgba(255,255,255,0.5)">No history yet</div>';
            return;
        }

        jobs.forEach(job => {
            const el = document.createElement('div');
            el.className = `history-item status-${job.status}`;
            if (currentJobId === job.job_id) el.classList.add('active');

            const date = new Date(job.created_at).toLocaleDateString();
            const sector = (job.result && job.result.sector) ? job.result.sector : 'Processing...';
            const title = job.result && job.result.codename ? (job.result.custom_name || job.result.codename) : `Job ${job.job_id}`;

            el.innerHTML = `
                <div class="job-date">${date} • ${job.status}</div>
                <div class="job-title">${escapeHtml(title)}</div>
                <div class="job-status">
                    <div class="status-dot-sm"></div>
                    <span>${sector}</span>
                </div>
                <div class="job-actions">
                    <button class="job-action-btn" onclick="event.stopPropagation(); viewJobDetails('${job.job_id}')" title="View Details">
                        👁️
                    </button>
                    ${job.status === 'completed' ? `
                        <button class="job-action-btn" onclick="event.stopPropagation(); editJobName('${job.job_id}', '${escapeHtml(title).replace(/'/g, "\\'")}')" title="Rename">
                            ✏️
                        </button>
                    ` : ''}
                    <button class="job-action-btn delete" onclick="event.stopPropagation(); deleteJob('${job.job_id}', '${escapeHtml(title).replace(/'/g, "\\'")}')" title="Delete">
                        🗑️
                    </button>
                </div>
            `;
            el.onclick = () => loadJobDetails(job);
            list.appendChild(el);
        });
    } catch (e) {
        list.innerHTML = '<div style="padding:10px;color:red">Failed to load history</div>';
    }
}

// ============================================
// History Item Actions
// ============================================

async function viewJobDetails(jobId) {
    try {
        const res = await fetch(`${API_BASE}/api/v1/jobs/${jobId}`);
        if (!res.ok) throw new Error('Failed to fetch job details');

        const job = await res.json();
        showJobDetailsModal(job);
    } catch (e) {
        showNotification('Failed to load job details', 'error');
    }
}

function showJobDetailsModal(job) {
    const modal = document.createElement('div');
    modal.className = 'job-details-modal';
    modal.id = 'jobDetailsModal';

    const date = new Date(job.created_at).toLocaleString();
    const completedDate = job.completed_at ? new Date(job.completed_at).toLocaleString() : 'N/A';
    const title = job.result?.custom_name || job.result?.codename || `Job ${job.job_id}`;
    const sector = job.result?.sector || 'Unknown';
    const processingTime = job.result?.processing_time ? `${(job.result.processing_time / 60).toFixed(1)} min` : 'N/A';
    const imagesCount = job.result?.images_count || 0;

    modal.innerHTML = `
        <div class="modal-backdrop" onclick="closeJobDetailsModal()"></div>
        <div class="modal-content job-details-content">
            <div class="modal-header">
                <h2>📋 Job Details</h2>
                <button class="btn-icon" onclick="closeJobDetailsModal()">✕</button>
            </div>
            <div class="modal-body">
                <div class="detail-section">
                    <h3>📊 General Information</h3>
                    <div class="detail-grid">
                        <div class="detail-item">
                            <span class="detail-label">Job ID</span>
                            <span class="detail-value">${job.job_id}</span>
                        </div>
                        <div class="detail-item">
                            <span class="detail-label">Project Name</span>
                            <span class="detail-value">${escapeHtml(title)}</span>
                        </div>
                        <div class="detail-item">
                            <span class="detail-label">Status</span>
                            <span class="detail-value status-badge ${job.status}">${job.status}</span>
                        </div>
                        <div class="detail-item">
                            <span class="detail-label">Sector</span>
                            <span class="detail-value">${sector}</span>
                        </div>
                    </div>
                </div>
                
                <div class="detail-section">
                    <h3>⏱️ Timeline</h3>
                    <div class="detail-grid">
                        <div class="detail-item">
                            <span class="detail-label">Created</span>
                            <span class="detail-value">${date}</span>
                        </div>
                        <div class="detail-item">
                            <span class="detail-label">Completed</span>
                            <span class="detail-value">${completedDate}</span>
                        </div>
                        <div class="detail-item">
                            <span class="detail-label">Processing Time</span>
                            <span class="detail-value">${processingTime}</span>
                        </div>
                        <div class="detail-item">
                            <span class="detail-label">Progress</span>
                            <span class="detail-value">${job.progress}%</span>
                        </div>
                    </div>
                </div>
                
                ${job.status === 'completed' && job.result ? `
                    <div class="detail-section">
                        <h3>📁 Generated Files</h3>
                        <div class="detail-grid">
                            <div class="detail-item full-width">
                                <span class="detail-label">Presentation</span>
                                <span class="detail-value file-link">${job.result.ppt_filename || 'N/A'}</span>
                            </div>
                            <div class="detail-item">
                                <span class="detail-label">Images Added</span>
                                <span class="detail-value">${imagesCount}</span>
                            </div>
                        </div>
                    </div>
                ` : ''}
                
                ${job.error ? `
                    <div class="detail-section error-section">
                        <h3>⚠️ Error</h3>
                        <div class="error-message">${escapeHtml(job.error)}</div>
                    </div>
                ` : ''}
            </div>
            <div class="modal-footer">
                ${job.status === 'completed' ? `
                    <button class="btn btn-primary" onclick="loadJobAndClose('${job.job_id}')">
                        📄 View Results
                    </button>
                    <button class="btn btn-secondary" onclick="downloadFromHistory('${job.job_id}')">
                        ⬇️ Download PPT
                    </button>
                ` : ''}
                <button class="btn btn-secondary" onclick="closeJobDetailsModal()">Close</button>
            </div>
        </div>
    `;

    document.body.appendChild(modal);
    setTimeout(() => modal.classList.add('show'), 10);
}

function closeJobDetailsModal() {
    const modal = document.getElementById('jobDetailsModal');
    if (modal) {
        modal.classList.remove('show');
        setTimeout(() => modal.remove(), 300);
    }
}

async function loadJobAndClose(jobId) {
    closeJobDetailsModal();
    const res = await fetch(`${API_BASE}/api/v1/jobs/${jobId}`);
    const job = await res.json();
    loadJobDetails(job);
}

async function downloadFromHistory(jobId) {
    window.open(`${API_BASE}/api/v1/download/${jobId}`, '_blank');
}

function editJobName(jobId, currentName) {
    const newName = prompt('Enter new name for this project:', currentName);
    if (newName && newName.trim() && newName !== currentName) {
        renameJob(jobId, newName.trim());
    }
}

async function renameJob(jobId, newName) {
    try {
        const formData = new FormData();
        formData.append('name', newName);

        const res = await fetch(`${API_BASE}/api/v1/jobs/${jobId}`, {
            method: 'PATCH',
            body: formData
        });

        if (!res.ok) throw new Error('Failed to rename');

        showNotification(`Renamed to "${newName}"`, 'success');
        loadJobs(); // Refresh the list
    } catch (e) {
        showNotification('Failed to rename job', 'error');
    }
}

async function deleteJob(jobId, title) {
    if (!confirm(`Are you sure you want to delete "${title}"?\n\nThis will remove the job from history but won't delete generated files.`)) {
        return;
    }

    try {
        console.log(`🗑️ Deleting job: ${jobId}`);
        const res = await fetch(`${API_BASE}/api/v1/jobs/${jobId}`, {
            method: 'DELETE'
        });

        if (!res.ok) {
            const errorData = await res.text();
            console.error('Delete failed:', res.status, errorData);
            throw new Error(`Failed to delete: ${res.status}`);
        }

        const result = await res.json();
        console.log('Delete result:', result);

        showNotification(`"${title}" deleted from history`, 'success');
        await loadJobs(); // Refresh the list
    } catch (e) {
        console.error('Delete error:', e);
        showNotification('Failed to delete job: ' + e.message, 'error');
    }
}

// ============================================
// MARKET INTELLIGENCE DASHBOARD - LIVE DATA
// ============================================

let dealChart = null;
let sectorChart = null;
let dealSizeChart = null;
let yoyChart = null;
let valuationRadarChart = null;
let sectorPerformanceChart = null;
let regionalFlowChart = null;
let weeklyActivityChart = null;
let marketDataCache = null;
let lastMarketFetch = 0;
const MARKET_CACHE_DURATION = 60000; // 1 minute cache

async function loadMarketIntelligence(forceRefresh = false) {
    const sector = document.getElementById('marketSectorFilter')?.value || 'all';
    const timeRange = document.getElementById('chartTimeRange')?.value || '12m';
    console.log(`🧠 Loading AI-POWERED market intelligence for sector: ${sector}`);

    // Show loading state
    showMarketLoadingState();

    try {
        // Fetch AI-powered data
        const now = Date.now();
        if (forceRefresh || !marketDataCache || now - lastMarketFetch > MARKET_CACHE_DURATION || marketDataCache.domain !== sector) {
            console.log('🧠 Fetching AI-powered market data...');

            // Create abort controller for timeout
            const controller = new AbortController();
            const timeoutId = setTimeout(() => controller.abort(), 30000); // 30 second timeout

            const res = await fetch(`${API_BASE}/api/v1/market-data/complete?sector=${sector}&refresh=${forceRefresh}`, {
                signal: controller.signal
            });
            clearTimeout(timeoutId);

            if (!res.ok) {
                throw new Error(`HTTP error: ${res.status}`);
            }

            marketDataCache = await res.json();
            lastMarketFetch = now;
            console.log('✅ AI market data received:', marketDataCache);

            // Check if server returned an error
            if (marketDataCache.error) {
                console.warn('⚠ Server returned error:', marketDataCache.error);
            }
        }

        // Update AI status based on actual data
        const hasLiveData = marketDataCache.is_live && !marketDataCache.error;
        updateAIStatus(marketDataCache.ai_powered || marketDataCache.ai_available);

        if (hasLiveData) {
            showLiveIndicator(true);
        } else {
            showLiveIndicator(false);
        }

        // Render AI-specific components
        renderAIAnalysis(marketDataCache.ai_analysis || {});
        renderAIPredictions(marketDataCache.ai_predictions || {});
        renderStockPrices(marketDataCache.stocks || []);
        renderMarketIndices(marketDataCache.indices || []);

        // Render standard components
        renderLiveTicker(marketDataCache.ticker || []);
        renderMarketSentiment(marketDataCache.sentiment || {});
        renderTopDeals(marketDataCache.top_deals || [], sector);
        renderSectorHeatmap(marketDataCache.sector_heatmap || []);
        renderGeoDistribution(marketDataCache.geo_distribution || []);
        renderInvestmentThemes(marketDataCache.investment_themes || marketDataCache.growth_drivers || [], sector);
        renderLiveDealFeed(marketDataCache.deal_feed || []);
        renderMarketMetrics(marketDataCache.metrics || {});
        renderMarketTrends(marketDataCache.growth_drivers || marketDataCache.trends || [], sector);

        // Render data sources section
        renderDataSources(marketDataCache);

        // IMPORTANT: Load all the charts with the data
        await loadMarketCharts(sector, timeRange, marketDataCache);

        // Update time
        const updateTimeEl = document.getElementById('lastUpdateTime');
        if (updateTimeEl) {
            updateTimeEl.textContent = `Updated ${marketDataCache.refresh_time || 'just now'}`;
        }

        // News with AI - Wrapped in try/catch
        try {
            await loadMarketNews(sector, forceRefresh);
        } catch (e) {
            console.error('News loading failed:', e);
        }

    } catch (error) {
        console.error('❌ Failed to load AI market data:', error);

        // Only trigger fallback if we don't have ANY cache or if the error was critical
        if (!marketDataCache) {
            showLiveIndicator(false);
            updateAIStatus(false);
            showNotification('Connection issue - check if the server is running', 'warning');
            loadFallbackMarketData(sector, timeRange);
        } else {
            // We have stale data, just show warning but keep UI up
            showNotification('Using cached data - refresh to try again', 'warning');
        }
    }
}

// ========== AI RENDER FUNCTIONS ==========

function updateAIStatus(aiAvailable) {
    const badge = document.getElementById('aiStatusBadge');
    const source = document.getElementById('analysisSource');

    if (badge) {
        badge.textContent = aiAvailable ? 'AI Active' : 'Web Intel';
        badge.style.background = aiAvailable ? 'rgba(76,175,80,0.2)' : 'rgba(0,188,212,0.2)';
        badge.style.color = aiAvailable ? '#4CAF50' : '#00bcd4';
    }
    if (source) {
        source.textContent = aiAvailable ? 'Janus AI + Web Intelligence' : 'Web Intelligence Engine';
    }
}

// Robust Markdown Parsing Helper - Human Readable Output
function parseMarkdown(text) {
    if (!text) return '';

    let html = String(text);

    // First, normalize line endings
    html = html.replace(/\r\n/g, '\n').replace(/\r/g, '\n');

    // Headers - convert to styled divs for better readability
    html = html.replace(/^### (.+)$/gm, '<div class="analysis-subheading">$1</div>');
    html = html.replace(/^## (.+)$/gm, '<div class="analysis-heading">$1</div>');
    html = html.replace(/^# (.+)$/gm, '<div class="analysis-title">$1</div>');

    // Bold - handle **text** and __text__
    html = html.replace(/\*\*([^*]+)\*\*/g, '<strong class="highlight-text">$1</strong>');
    html = html.replace(/__([^_]+)__/g, '<strong class="highlight-text">$1</strong>');

    // Italic - handle *text* and _text_ (simpler regex without lookbehind)
    html = html.replace(/\*([^*\n]+)\*/g, '<em>$1</em>');
    html = html.replace(/_([^_\n]+)_/g, '<em>$1</em>');

    // Bullet lists - convert to clean HTML list items
    html = html.replace(/^[\s]*[-•●]\s+(.+)$/gm, '<li class="analysis-bullet">$1</li>');

    // Numbered lists
    html = html.replace(/^[\s]*\d+\.\s+(.+)$/gm, '<li class="analysis-numbered">$1</li>');

    // Wrap consecutive list items in ul/ol tags
    html = html.replace(/(<li class="analysis-bullet">[^<]*<\/li>\n?)+/g, '<ul class="analysis-list">$&</ul>');
    html = html.replace(/(<li class="analysis-numbered">[^<]*<\/li>\n?)+/g, '<ol class="analysis-list">$&</ol>');

    // Convert double newlines to paragraph breaks
    html = html.replace(/\n\n+/g, '</p><p class="analysis-paragraph">');

    // Convert single newlines to line breaks (but not after tags)
    html = html.replace(/([^>])\n/g, '$1<br>');

    // Wrap in paragraph if not starting with a tag
    if (!html.startsWith('<')) {
        html = '<p class="analysis-paragraph">' + html + '</p>';
    }

    // Clean up empty paragraphs
    html = html.replace(/<p class="analysis-paragraph"><\/p>/g, '');
    html = html.replace(/<p class="analysis-paragraph"><br>/g, '<p class="analysis-paragraph">');

    // Handle inline code (backticks)
    html = html.replace(/`([^`]+)`/g, '<code class="inline-code">$1</code>');

    return html;
}

function renderAIAnalysis(analysis) {
    const container = document.getElementById('aiAnalysisContent');
    if (!container) return;

    if (!analysis || !analysis.content) {
        container.innerHTML = `
            <div class="ai-analysis-content">
                <p class="analysis-paragraph" style="color: rgba(255,255,255,0.6);">
                    Market analysis is loading. This may take a moment as we gather real-time data from multiple sources.
                </p>
                <p class="analysis-paragraph" style="color: rgba(255,255,255,0.5); font-size: 0.9em;">
                    Click <strong style="color: var(--accent-cyan);">Refresh</strong> to fetch the latest market intelligence.
                </p>
            </div>
        `;
        return;
    }

    // Use our robust parser for clean, human-readable output
    const renderedContent = parseMarkdown(analysis.content);

    container.innerHTML = `
        <div class="ai-analysis-content">
            ${renderedContent}
        </div>
        <div class="analysis-footer">
            <span class="analysis-source">
                ${analysis.generated ? '🧠' : '🌐'} ${analysis.source || (analysis.generated ? 'AI Analysis' : 'Web Intelligence')}
            </span>
            <span class="analysis-time">
                ${new Date(analysis.timestamp || Date.now()).toLocaleTimeString()}
            </span>
            ${analysis.news_count ? `<span class="analysis-news-count">📰 Based on ${analysis.news_count} sources</span>` : ''}
        </div>
    `;
}

function renderAIPredictions(predictionsData) {
    const container = document.getElementById('aiPredictions');
    if (!container) return;

    const predictions = predictionsData.predictions || {};
    if (Object.keys(predictions).length === 0) {
        container.innerHTML = `<div style="color: rgba(255,255,255,0.5);">Loading predictions...</div>`;
        return;
    }

    const dealVol = predictions.deal_volume_6m || {};
    const valuation = predictions.valuation_trend || {};
    const hotSegments = predictions.hot_subsegments || [];

    container.innerHTML = `
        <div style="padding: 0.75rem; background: rgba(255,215,0,0.1); border-radius: 8px; border-left: 3px solid #FFD700;">
            <div style="font-size: 0.8rem; color: rgba(255,255,255,0.6);">6-Month Deal Forecast</div>
            <div style="font-size: 1.4rem; font-weight: 700; color: #FFD700;">${dealVol.forecast || '--'} Deals</div>
            <div style="display: flex; gap: 1rem; font-size: 0.75rem; margin-top: 0.25rem;">
                <span style="color: #4CAF50;">${dealVol.change || '+10%'}</span>
                <span style="color: rgba(255,255,255,0.5);">${dealVol.confidence || '80%'} conf.</span>
            </div>
        </div>
        <div style="padding: 0.75rem; background: rgba(0,188,212,0.1); border-radius: 8px; border-left: 3px solid #00bcd4;">
            <div style="font-size: 0.8rem; color: rgba(255,255,255,0.6);">Valuation Trend</div>
            <div style="font-size: 1.1rem; font-weight: 600; color: #00bcd4;">${valuation.direction || 'Stable'}</div>
            <div style="font-size: 0.75rem; color: rgba(255,255,255,0.5);">${valuation.ev_ebitda_range || '10-15x'} EV/EBITDA</div>
        </div>
        <div style="padding: 0.75rem; background: rgba(255,107,138,0.1); border-radius: 8px; border-left: 3px solid #ff6b8a;">
            <div style="font-size: 0.8rem; color: rgba(255,255,255,0.6); margin-bottom: 0.5rem;">Hot Sub-Segments</div>
            <div style="display: flex; flex-wrap: wrap; gap: 0.4rem;">
                ${hotSegments.map(seg => `<span style="padding: 0.25rem 0.5rem; background: rgba(255,107,138,0.2); border-radius: 12px; font-size: 0.75rem; color: #ff6b8a;">${seg}</span>`).join('')}
            </div>
        </div>
        ${predictions.ai_insight ? `<div style="padding: 0.75rem; background: rgba(156,39,176,0.1); border-radius: 8px; font-size: 0.85rem; color: rgba(255,255,255,0.8); line-height: 1.5;">💡 ${predictions.ai_insight.substring(0, 200)}...</div>` : ''}
    `;
}

function renderStockPrices(stocks) {
    const container = document.getElementById('stockPrices');
    const timeEl = document.getElementById('stockUpdateTime');
    if (!container) return;

    if (timeEl) timeEl.textContent = new Date().toLocaleTimeString();

    if (!stocks || stocks.length === 0) {
        container.innerHTML = `
                <div style="color: rgba(255,255,255,0.5); padding: 0.75rem; text-align: center;">
                    <div style="font-size: 1.2rem; margin-bottom: 0.5rem;">📊</div>
                    <div style="font-size: 0.85rem;">Stock data unavailable</div>
                    <div style="font-size: 0.75rem; margin-top: 0.25rem; color: rgba(255,255,255,0.35);">Market may be closed or API limit reached</div>
                </div>
            `;
        return;
    }

    container.innerHTML = stocks.map(stock => {
        const isPositive = stock.change_pct >= 0;
        const color = isPositive ? '#4CAF50' : '#ff6b8a';
        return `
            <div style="display: flex; justify-content: space-between; align-items: center; padding: 0.5rem 0.75rem; background: rgba(255,255,255,0.02); border-radius: 6px; border-left: 2px solid ${color};">
                <div>
                    <div style="font-weight: 600; color: #fff; font-size: 0.9rem;">${stock.symbol}</div>
                    <div style="font-size: 0.7rem; color: rgba(255,255,255,0.5);">${stock.volume || ''}</div>
                </div>
                <div style="text-align: right;">
                    <div style="font-weight: 600; color: ${color};">₹${stock.price?.toLocaleString() || '--'}</div>
                    <div style="font-size: 0.75rem; color: ${color};">${isPositive ? '▲' : '▼'} ${Math.abs(stock.change_pct || 0).toFixed(2)}%</div>
                </div>
            </div>
        `;
    }).join('');
}

function renderMarketIndices(indices) {
    const container = document.getElementById('marketIndices');
    if (!container) return;

    if (!indices || indices.length === 0) {
        container.innerHTML = `
                <div style="color: rgba(255,255,255,0.5); padding: 1rem; text-align: center;">
                    <div style="font-size: 1.2rem; margin-bottom: 0.5rem;">📈</div>
                    <div style="font-size: 0.85rem;">Index data unavailable</div>
                </div>
            `;
        return;
    }

    container.innerHTML = indices.map(index => {
        const isPositive = index.change_pct >= 0;
        const color = isPositive ? '#4CAF50' : '#ff6b8a';
        return `
            <div style="padding: 1rem; background: ${isPositive ? 'rgba(76,175,80,0.1)' : 'rgba(255,107,138,0.1)'}; border-radius: 10px; border: 1px solid ${color}30;">
                <div style="font-size: 0.8rem; color: rgba(255,255,255,0.6);">${index.name}</div>
                <div style="font-size: 1.3rem; font-weight: 700; color: ${color};">${index.value?.toLocaleString() || '--'}</div>
                <div style="font-size: 0.8rem; color: ${color};">${isPositive ? '▲' : '▼'} ${Math.abs(index.change_pct || 0).toFixed(2)}%</div>
            </div>
        `;
    }).join('');
}

function showMarketLoadingState() {
    const containers = ['liveTicker', 'marketSentiment', 'topDeals', 'sectorHeatmap',
        'geoDistribution', 'investmentThemes', 'liveDealFeed', 'marketTrends',
        'aiAnalysisContent', 'aiPredictions', 'stockPrices', 'marketIndices'];

    containers.forEach(id => {
        const el = document.getElementById(id);
        if (el) {
            el.innerHTML = `
                <div style="display: flex; align-items: center; gap: 0.5rem; padding: 1rem; color: rgba(255,255,255,0.5);">
                    <div class="mini-spinner"></div>
                    <span>Loading...</span>
                </div>
            `;
        }
    });
}

function showLiveIndicator(isLive) {
    // Add or update live indicator
    let indicator = document.getElementById('liveDataIndicator');
    if (!indicator) {
        indicator = document.createElement('div');
        indicator.id = 'liveDataIndicator';
        indicator.style.cssText = `
            position: fixed; bottom: 20px; right: 20px; padding: 0.5rem 1rem;
            background: ${isLive ? 'rgba(76, 175, 80, 0.9)' : 'rgba(255, 107, 138, 0.9)'};
            color: white; border-radius: 20px; font-size: 0.8rem; font-weight: 600;
            display: flex; align-items: center; gap: 0.5rem; z-index: 1000;
            animation: fadeIn 0.3s ease;
        `;
        document.body.appendChild(indicator);
    }

    indicator.innerHTML = isLive
        ? `<span style="width: 8px; height: 8px; background: white; border-radius: 50%; animation: pulse 1s infinite;"></span> LIVE DATA`
        : `<span>⚠️</span> CACHED DATA`;

    // Auto-hide after 5 seconds
    setTimeout(() => {
        indicator.style.opacity = '0.6';
    }, 5000);
}

function renderLiveTicker(tickerData) {
    const ticker = document.getElementById('liveTicker');
    if (!ticker) return;

    if (!tickerData || tickerData.length === 0) {
        ticker.innerHTML = '<span class="ticker-item">📊 Live M&A headlines loading... Click Refresh for latest updates</span>';
        return;
    }

    ticker.innerHTML = tickerData.map(item =>
        `<a href="${item.url || '#'}" target="_blank" class="ticker-item" style="text-decoration: none; color: inherit;">${item.text}</a>`
    ).join(' • ');

    // Animate ticker
    ticker.style.animation = 'none';
    ticker.offsetHeight; // Trigger reflow
    ticker.style.animation = 'ticker 60s linear infinite';
}

function renderMarketSentiment(sentiment) {
    const container = document.getElementById('marketSentiment');
    if (!container) return;

    const score = sentiment.score || 70;
    const label = sentiment.label || 'Neutral';
    const color = sentiment.color || '#FFD700';

    container.innerHTML = `
        <div style="display: flex; align-items: center; gap: 1rem;">
            <div style="position: relative; width: 60px; height: 60px;">
                <svg width="60" height="60" viewBox="0 0 36 36">
                    <path d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831"
                          fill="none" stroke="rgba(255,255,255,0.1)" stroke-width="3"/>
                    <path d="M18 2.0845 a 15.9155 15.9155 0 0 1 0 31.831 a 15.9155 15.9155 0 0 1 0 -31.831"
                          fill="none" stroke="${color}" stroke-width="3"
                          stroke-dasharray="${score}, 100" stroke-linecap="round"
                          style="transition: stroke-dasharray 1s ease;"/>
                </svg>
                <span style="position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%); font-weight: 700; color: ${color}; font-size: 0.9rem;">${score}</span>
            </div>
            <div>
                <div style="font-weight: 600; color: ${color}; font-size: 1.1rem;">${label}</div>
                <div style="color: rgba(255,255,255,0.5); font-size: 0.8rem;">Market Sentiment</div>
                ${sentiment.is_live !== false ? '<div style="color: #4CAF50; font-size: 0.7rem;">🟢 Live</div>' : ''}
            </div>
        </div>
    `;
}

function renderTopDeals(deals, sector) {
    const container = document.getElementById('topDeals');
    if (!container) return;

    if (!deals || deals.length === 0) {
        container.innerHTML = `
            <div style="padding: 1rem; color: rgba(255,255,255,0.5); text-align: center;">
                <p>No recent deals found for ${sector === 'all' ? 'all sectors' : sector}</p>
                <button onclick="loadMarketIntelligence(true)" class="btn btn-secondary btn-sm" style="margin-top: 0.5rem;">Refresh</button>
            </div>
        `;
        return;
    }

    container.innerHTML = deals.slice(0, 5).map((deal, i) => `
        <div class="deal-item" style="animation-delay: ${i * 0.1}s;">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <div>
                    <span style="color: #00bcd4; font-weight: 600;">${escapeHtml(deal.acquirer)}</span>
                    <span style="color: rgba(255,255,255,0.4); margin: 0 0.5rem;">→</span>
                    <span style="color: #fff;">${escapeHtml(deal.target)}</span>
                </div>
                <span style="color: #4CAF50; font-weight: 700; font-size: 1.1rem;">${deal.value}</span>
            </div>
            <div style="display: flex; gap: 0.75rem; margin-top: 0.5rem; flex-wrap: wrap;">
                <span style="background: rgba(0,188,212,0.15); color: #00bcd4; padding: 0.2rem 0.5rem; border-radius: 4px; font-size: 0.75rem;">${deal.deal_type || 'Strategic'}</span>
                <span style="color: rgba(255,255,255,0.4); font-size: 0.8rem;">${deal.date}</span>
                ${deal.source ? `<span style="color: rgba(255,255,255,0.3); font-size: 0.7rem;">${deal.source}</span>` : ''}
            </div>
            ${deal.url ? `<a href="${deal.url}" target="_blank" style="font-size: 0.75rem; color: #ff6b8a; text-decoration: none; margin-top: 0.25rem; display: inline-block;">Read more →</a>` : ''}
        </div>
    `).join('');
}

function renderSectorHeatmap(heatmapData) {
    const container = document.getElementById('sectorHeatmap');
    if (!container) return;

    const getHeatColor = (activity) => {
        if (activity >= 80) return '#ff6b8a';
        if (activity >= 60) return '#FFD700';
        if (activity >= 40) return '#4CAF50';
        return '#00bcd4';
    };

    if (!heatmapData || heatmapData.length === 0) {
        container.innerHTML = '<div style="padding: 1rem; color: rgba(255,255,255,0.5);">Loading sector data...</div>';
        return;
    }

    container.innerHTML = `
        <div style="display: grid; grid-template-columns: repeat(4, 1fr); gap: 0.5rem;">
            ${heatmapData.map(s => `
                <div class="heatmap-cell" style="background: ${getHeatColor(s.activity)}20; border: 1px solid ${getHeatColor(s.activity)}40; padding: 0.75rem; border-radius: 8px; text-align: center; transition: transform 0.2s;" onmouseover="this.style.transform='scale(1.05)'" onmouseout="this.style.transform='scale(1)'">
                    <div style="font-weight: 600; color: ${getHeatColor(s.activity)}; font-size: 0.85rem;">${s.name}</div>
                    <div style="font-size: 1.2rem; font-weight: 700; color: #fff;">${s.deals}</div>
                    <div style="color: rgba(255,255,255,0.5); font-size: 0.7rem;">${s.value}</div>
                </div>
            `).join('')}
        </div>
        <div style="display: flex; justify-content: center; gap: 1rem; margin-top: 1rem; font-size: 0.75rem;">
            <span><span style="display: inline-block; width: 12px; height: 12px; background: #ff6b8a; border-radius: 2px; margin-right: 4px;"></span>Very Hot</span>
            <span><span style="display: inline-block; width: 12px; height: 12px; background: #FFD700; border-radius: 2px; margin-right: 4px;"></span>Hot</span>
            <span><span style="display: inline-block; width: 12px; height: 12px; background: #4CAF50; border-radius: 2px; margin-right: 4px;"></span>Active</span>
            <span><span style="display: inline-block; width: 12px; height: 12px; background: #00bcd4; border-radius: 2px; margin-right: 4px;"></span>Moderate</span>
        </div>
    `;
}

function renderGeoDistribution(geoData) {
    const container = document.getElementById('geoDistribution');
    if (!container) return;

    if (!geoData || geoData.length === 0) {
        container.innerHTML = '<div style="padding: 1rem; color: rgba(255,255,255,0.5);">Loading geographic data...</div>';
        return;
    }

    container.innerHTML = geoData.map(r => `
        <div style="margin-bottom: 0.75rem;">
            <div style="display: flex; justify-content: space-between; margin-bottom: 0.25rem;">
                <span style="font-size: 0.85rem; color: rgba(255,255,255,0.8);">${r.name}</span>
                <span style="font-size: 0.85rem; color: ${r.color}; font-weight: 600;">${r.value}</span>
            </div>
            <div class="geo-bar" style="background: rgba(255,255,255,0.1); border-radius: 4px; height: 8px; overflow: hidden;">
                <div class="geo-bar-fill" style="width: ${r.pct}%; background: linear-gradient(90deg, ${r.color}, ${r.color}88); height: 100%; transition: width 1s ease; border-radius: 4px;"></div>
            </div>
        </div>
    `).join('');
}

function renderInvestmentThemes(themes, sector) {
    const container = document.getElementById('investmentThemes');
    if (!container) return;

    const colors = ['#00bcd4', '#ff6b8a', '#FFD700', '#4CAF50', '#9c27b0', '#FF9800', '#03A9F4', '#E91E63'];

    if (!themes || themes.length === 0) {
        container.innerHTML = '<div style="padding: 1rem; color: rgba(255,255,255,0.5);">Loading themes...</div>';
        return;
    }

    container.innerHTML = themes.map((theme, i) => `
        <span class="theme-tag" style="background: ${colors[i % colors.length]}20; color: ${colors[i % colors.length]}; border: 1px solid ${colors[i % colors.length]}40; padding: 0.35rem 0.75rem; border-radius: 20px; font-size: 0.85rem; margin: 0.25rem; display: inline-block; transition: transform 0.2s;" onmouseover="this.style.transform='scale(1.1)'" onmouseout="this.style.transform='scale(1)'">
            ${theme}
        </span>
    `).join('');
}

function renderLiveDealFeed(feedItems) {
    const container = document.getElementById('liveDealFeed');
    if (!container) return;

    const typeColors = {
        'alert': '#ff6b8a',
        'update': '#00bcd4',
        'closed': '#4CAF50',
        'rumor': '#FFD700'
    };

    if (!feedItems || feedItems.length === 0) {
        container.innerHTML = '<div style="padding: 1rem; color: rgba(255,255,255,0.5);">Loading deal feed...</div>';
        return;
    }

    container.innerHTML = feedItems.map((item, i) => `
        <div style="padding: 0.75rem; background: rgba(255,255,255,0.02); border-radius: 8px; border-left: 3px solid ${typeColors[item.type] || '#00bcd4'}; animation: fadeIn 0.3s ease ${i * 0.1}s both; margin-bottom: 0.5rem;">
            <div style="display: flex; justify-content: space-between; align-items: flex-start;">
                <span style="color: rgba(255,255,255,0.9); font-size: 0.9rem;">${item.text}</span>
            </div>
            <div style="display: flex; justify-content: space-between; align-items: center; margin-top: 0.25rem;">
                <span style="color: rgba(255,255,255,0.4); font-size: 0.75rem;">${item.time}</span>
                ${item.url ? `<a href="${item.url}" target="_blank" style="color: #00bcd4; font-size: 0.7rem; text-decoration: none;">View →</a>` : ''}
            </div>
        </div>
    `).join('');
}

function renderMarketMetrics(metrics) {
    // Update metrics display
    const dealVolume = document.getElementById('metricDealVolume');
    const dealTrend = document.getElementById('metricDealTrend');
    const dealValue = document.getElementById('metricDealValue');
    const valueTrend = document.getElementById('metricValueTrend');
    const avgMultiple = document.getElementById('metricAvgMultiple');
    const cagr = document.getElementById('metricCAGR');

    if (dealVolume) dealVolume.textContent = metrics.deal_volume || metrics.deal_volume_formatted || '---';
    if (dealTrend) {
        const trend = metrics.deal_trend || 0;
        dealTrend.innerHTML = `<span style="color: ${trend >= 0 ? '#4CAF50' : '#ff6b8a'}">
            ${trend >= 0 ? '↑' : '↓'} ${Math.abs(trend)}% YoY</span>`;
    }
    if (dealValue) dealValue.textContent = metrics.deal_value || metrics.total_value_formatted || '---';
    if (valueTrend) {
        const vTrend = metrics.value_trend || 0;
        valueTrend.innerHTML = `<span style="color: ${vTrend >= 0 ? '#4CAF50' : '#ff6b8a'}">
            ${vTrend >= 0 ? '↑' : '↓'} ${Math.abs(vTrend)}% YoY</span>`;
    }
    if (avgMultiple) avgMultiple.textContent = metrics.avg_multiple || metrics.avg_multiple_formatted || '---';
    if (cagr) cagr.textContent = metrics.cagr || `${metrics.market_cagr}%` || '---';
}

function renderMarketTrends(trends, sector) {
    const container = document.getElementById('marketTrends');
    if (!container) return;

    if (!trends || trends.length === 0) {
        container.innerHTML = '<div style="padding: 1rem; color: rgba(255,255,255,0.5);">No trends available</div>';
        return;
    }

    // Handle both string arrays and object arrays
    const icons = ['📈', '🚀', '💡', '🔥', '⚡', '🎯', '💰', '🌐'];

    container.innerHTML = trends.map((trend, i) => {
        // If trend is a string, convert to object
        const trendObj = typeof trend === 'string' ? {
            title: trend,
            description: `Key growth driver for ${sector || 'this sector'}`,
            change: '+' + (5 + Math.floor(Math.random() * 15)) + '%',
            icon: icons[i % icons.length]
        } : trend;

        const changeVal = trendObj.change || '+10%';
        const isPositive = changeVal.toString().includes('+') || !changeVal.toString().includes('-');

        return `
        <div class="trend-card" style="background: rgba(255,255,255,0.03); padding: 1rem; border-radius: 10px; border-left: 3px solid ${isPositive ? '#4CAF50' : '#ff6b8a'}; margin-bottom: 0.5rem;">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <div style="display: flex; gap: 0.5rem; align-items: center; flex: 1;">
                    <span style="font-size: 1.2rem;">${trendObj.icon || icons[i % icons.length]}</span>
                    <div>
                        <div style="font-weight: 600; color: #fff; font-size: 0.9rem;">${trendObj.title}</div>
                        ${trendObj.description ? `<div style="color: rgba(255,255,255,0.5); font-size: 0.75rem;">${trendObj.description}</div>` : ''}
                    </div>
                </div>
                <a href="#" style="color: #00bcd4; font-size: 0.8rem; text-decoration: none;">View →</a>
            </div>
        </div>
    `}).join('');
}

// ========== DATA SOURCES RENDERING ==========
function renderDataSources(data) {
    const newsSourcesEl = document.getElementById('newsSources');
    const stockSourcesEl = document.getElementById('stockSources');
    const aiSourcesEl = document.getElementById('aiSources');
    const allSourcesEl = document.getElementById('allSourcesList');
    const sourceCountEl = document.getElementById('sourceCount');
    const newsCountEl = document.getElementById('newsSourceCount');
    const stockCountEl = document.getElementById('stockSourceCount');
    const aiCountEl = document.getElementById('aiSourceCount');

    if (!newsSourcesEl || !stockSourcesEl || !aiSourcesEl) return;

    // Collect all sources
    const allSources = [];

    // 1. News Sources - extract from news items
    const news = data.news || [];
    const newsSources = [];
    const seenUrls = new Set();

    news.forEach((item, idx) => {
        if (item.url && !seenUrls.has(item.url)) {
            seenUrls.add(item.url);
            const source = {
                type: 'news',
                name: item.source || extractDomain(item.url),
                url: item.url,
                title: item.title || 'News Article',
                date: item.date || 'Recent',
                isLive: item.is_live !== false
            };
            newsSources.push(source);
            allSources.push(source);
        }
    });

    // 2. Stock Data Sources
    const stocks = data.stocks || [];
    const stockSources = [];

    // Add Yahoo Finance as primary stock source
    if (stocks.length > 0) {
        stockSources.push({
            type: 'stock',
            name: 'Yahoo Finance',
            url: 'https://finance.yahoo.com',
            title: 'Real-time Stock Prices',
            symbols: stocks.map(s => s.symbol).join(', '),
            isLive: true
        });
        allSources.push(stockSources[0]);

        // Add individual stock pages
        stocks.forEach(stock => {
            const source = {
                type: 'stock',
                name: `${stock.symbol} - ${stock.name || stock.symbol}`,
                url: `https://finance.yahoo.com/quote/${stock.symbol}.NS`,
                title: `${stock.name || stock.symbol} Stock Data`,
                price: stock.price,
                change: stock.change_pct || stock.change,
                isLive: true
            };
            stockSources.push(source);
            allSources.push(source);
        });
    }

    // Add indices
    const indices = data.indices || [];
    indices.forEach(index => {
        const source = {
            type: 'stock',
            name: index.name || index.symbol,
            url: `https://finance.yahoo.com/quote/${encodeURIComponent(index.symbol || index.name)}`,
            title: `${index.name} Index`,
            value: index.value,
            isLive: true
        };
        stockSources.push(source);
        allSources.push(source);
    });

    // 3. AI & Analysis Sources
    const aiSources = [];

    // AI Model
    if (data.ai_powered || data.ai_available) {
        aiSources.push({
            type: 'ai',
            name: 'Janus Pro 7B (Local)',
            url: 'http://localhost:11434',
            title: 'Local AI Model via Ollama',
            status: data.ai_powered ? 'Active' : 'Available',
            isLive: true
        });
    }

    // Web scraping engine
    aiSources.push({
        type: 'ai',
        name: 'DuckDuckGo Search API',
        url: 'https://duckduckgo.com',
        title: 'Web News Scraping Engine',
        status: 'Active',
        isLive: true
    });

    // Analysis engine
    if (data.ai_analysis && data.ai_analysis.source) {
        aiSources.push({
            type: 'ai',
            name: data.ai_analysis.source,
            url: '#',
            title: 'Market Analysis Generator',
            timestamp: data.ai_analysis.timestamp,
            isLive: data.ai_analysis.generated
        });
    }

    allSources.push(...aiSources);

    // Update counts
    if (sourceCountEl) sourceCountEl.textContent = `${allSources.length} sources active`;
    if (newsCountEl) newsCountEl.textContent = newsSources.length;
    if (stockCountEl) stockCountEl.textContent = stockSources.length;
    if (aiCountEl) aiCountEl.textContent = aiSources.length;

    // Render News Sources
    newsSourcesEl.innerHTML = newsSources.length > 0 ? newsSources.map((s, i) => `
        <a href="${s.url}" target="_blank" rel="noopener" style="display: block; padding: 0.5rem; background: rgba(0,188,212,0.05); border-radius: 6px; text-decoration: none; transition: all 0.2s; border-left: 2px solid transparent;" onmouseover="this.style.borderLeftColor='#00bcd4'; this.style.background='rgba(0,188,212,0.1)'" onmouseout="this.style.borderLeftColor='transparent'; this.style.background='rgba(0,188,212,0.05)'">
            <div style="display: flex; justify-content: space-between; align-items: flex-start;">
                <div style="flex: 1; min-width: 0;">
                    <div style="color: #00bcd4; font-size: 0.8rem; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">${s.name}</div>
                    <div style="color: rgba(255,255,255,0.7); font-size: 0.75rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;" title="${s.title}">${s.title.substring(0, 50)}${s.title.length > 50 ? '...' : ''}</div>
                </div>
                <div style="display: flex; align-items: center; gap: 0.25rem; margin-left: 0.5rem;">
                    ${s.isLive ? '<span style="width: 6px; height: 6px; background: #4CAF50; border-radius: 50%;"></span>' : ''}
                    <span style="color: rgba(255,255,255,0.4); font-size: 0.65rem;">${s.date}</span>
                </div>
            </div>
        </a>
    `).join('') : '<div style="color: rgba(255,255,255,0.4); font-size: 0.8rem; text-align: center; padding: 1rem;">No news sources available</div>';

    // Render Stock Sources
    stockSourcesEl.innerHTML = stockSources.length > 0 ? stockSources.map((s, i) => `
        <a href="${s.url}" target="_blank" rel="noopener" style="display: block; padding: 0.5rem; background: rgba(76,175,80,0.05); border-radius: 6px; text-decoration: none; transition: all 0.2s; border-left: 2px solid transparent;" onmouseover="this.style.borderLeftColor='#4CAF50'; this.style.background='rgba(76,175,80,0.1)'" onmouseout="this.style.borderLeftColor='transparent'; this.style.background='rgba(76,175,80,0.05)'">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <div>
                    <div style="color: #4CAF50; font-size: 0.8rem; font-weight: 600;">${s.name}</div>
                    <div style="color: rgba(255,255,255,0.5); font-size: 0.7rem;">${s.title}</div>
                </div>
                <div style="text-align: right;">
                    ${s.price ? `<div style="color: #fff; font-size: 0.8rem; font-weight: 600;">${s.price}</div>` : ''}
                    ${s.change !== undefined ? `<div style="color: ${s.change >= 0 ? '#4CAF50' : '#ff6b8a'}; font-size: 0.7rem;">${s.change >= 0 ? '+' : ''}${typeof s.change === 'number' ? s.change.toFixed(2) : s.change}%</div>` : ''}
                    ${s.symbols ? `<div style="color: rgba(255,255,255,0.4); font-size: 0.65rem;">${s.symbols.substring(0, 30)}...</div>` : ''}
                </div>
            </div>
        </a>
    `).join('') : '<div style="color: rgba(255,255,255,0.4); font-size: 0.8rem; text-align: center; padding: 1rem;">No stock sources available</div>';

    // Render AI Sources
    aiSourcesEl.innerHTML = aiSources.length > 0 ? aiSources.map((s, i) => `
        <div style="padding: 0.5rem; background: rgba(156,39,176,0.05); border-radius: 6px; border-left: 2px solid ${s.isLive ? '#9c27b0' : '#666'};">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <div>
                    <div style="color: #9c27b0; font-size: 0.8rem; font-weight: 600;">${s.name}</div>
                    <div style="color: rgba(255,255,255,0.5); font-size: 0.7rem;">${s.title}</div>
                </div>
                <div style="display: flex; align-items: center; gap: 0.3rem;">
                    <span style="width: 6px; height: 6px; background: ${s.isLive ? '#4CAF50' : '#666'}; border-radius: 50%; ${s.isLive ? 'animation: blink 1s infinite;' : ''}"></span>
                    <span style="color: ${s.isLive ? '#4CAF50' : '#666'}; font-size: 0.7rem;">${s.status || (s.isLive ? 'Active' : 'Offline')}</span>
                </div>
            </div>
        </div>
    `).join('') : '<div style="color: rgba(255,255,255,0.4); font-size: 0.8rem; text-align: center; padding: 1rem;">No AI sources available</div>';

    // Render All Sources List
    if (allSourcesEl) {
        allSourcesEl.innerHTML = `
            <table style="width: 100%; border-collapse: collapse; font-size: 0.8rem;">
                <thead>
                    <tr style="border-bottom: 1px solid rgba(255,255,255,0.1);">
                        <th style="text-align: left; padding: 0.5rem; color: rgba(255,255,255,0.6);">Type</th>
                        <th style="text-align: left; padding: 0.5rem; color: rgba(255,255,255,0.6);">Source</th>
                        <th style="text-align: left; padding: 0.5rem; color: rgba(255,255,255,0.6);">Description</th>
                        <th style="text-align: center; padding: 0.5rem; color: rgba(255,255,255,0.6);">Status</th>
                        <th style="text-align: right; padding: 0.5rem; color: rgba(255,255,255,0.6);">Link</th>
                    </tr>
                </thead>
                <tbody>
                    ${allSources.map((s, i) => `
                        <tr style="border-bottom: 1px solid rgba(255,255,255,0.05); ${i % 2 === 0 ? 'background: rgba(255,255,255,0.02);' : ''}">
                            <td style="padding: 0.5rem;">
                                <span style="padding: 0.15rem 0.4rem; border-radius: 4px; font-size: 0.7rem; background: ${s.type === 'news' ? 'rgba(0,188,212,0.2)' : s.type === 'stock' ? 'rgba(76,175,80,0.2)' : 'rgba(156,39,176,0.2)'}; color: ${s.type === 'news' ? '#00bcd4' : s.type === 'stock' ? '#4CAF50' : '#9c27b0'};">
                                    ${s.type === 'news' ? '📰 News' : s.type === 'stock' ? '📈 Stock' : '🤖 AI'}
                                </span>
                            </td>
                            <td style="padding: 0.5rem; color: #fff; font-weight: 500;">${s.name}</td>
                            <td style="padding: 0.5rem; color: rgba(255,255,255,0.6); max-width: 200px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;" title="${s.title}">${s.title}</td>
                            <td style="padding: 0.5rem; text-align: center;">
                                <span style="display: inline-flex; align-items: center; gap: 0.25rem;">
                                    <span style="width: 6px; height: 6px; background: ${s.isLive ? '#4CAF50' : '#666'}; border-radius: 50%;"></span>
                                    <span style="color: ${s.isLive ? '#4CAF50' : '#666'}; font-size: 0.7rem;">${s.isLive ? 'Live' : 'Cached'}</span>
                                </span>
                            </td>
                            <td style="padding: 0.5rem; text-align: right;">
                                ${s.url && s.url !== '#' ? `<a href="${s.url}" target="_blank" rel="noopener" style="color: #00bcd4; text-decoration: none; font-size: 0.75rem;">Open ↗</a>` : '<span style="color: rgba(255,255,255,0.3);">-</span>'}
                            </td>
                        </tr>
                    `).join('')}
                </tbody>
            </table>
            <div style="margin-top: 1rem; padding-top: 1rem; border-top: 1px solid rgba(255,255,255,0.1); display: flex; justify-content: space-between; align-items: center;">
                <span style="color: rgba(255,255,255,0.5); font-size: 0.75rem;">Total: ${allSources.length} sources</span>
                <span style="color: rgba(255,255,255,0.4); font-size: 0.7rem;">Last updated: ${data.refresh_time || new Date().toLocaleTimeString()}</span>
            </div>
        `;
    }
}

// Helper function to extract domain from URL
function extractDomain(url) {
    try {
        const domain = new URL(url).hostname;
        return domain.replace('www.', '');
    } catch {
        return 'Unknown Source';
    }
}

async function loadMarketCharts(sector, timeRange = '12m', liveData = null) {
    // Destroy ALL existing charts to prevent memory leaks
    const chartsToDestroy = [dealChart, sectorChart, dealSizeChart, yoyChart,
        valuationRadarChart, sectorPerformanceChart,
        regionalFlowChart, weeklyActivityChart];
    chartsToDestroy.forEach(chart => chart?.destroy());
    dealChart = sectorChart = dealSizeChart = yoyChart = null;
    valuationRadarChart = sectorPerformanceChart = regionalFlowChart = weeklyActivityChart = null;

    // Get chart data from API response or generate realistic data
    const chartData = liveData?.chart_data || generateAllChartData(liveData, sector);

    console.log('📊 Rendering charts with data:', chartData);

    // Common chart options for consistent styling
    const commonOptions = {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
            legend: {
                labels: { color: 'rgba(255,255,255,0.8)', font: { size: 11 } }
            },
            tooltip: {
                backgroundColor: 'rgba(26, 18, 37, 0.95)',
                titleColor: '#fff',
                bodyColor: 'rgba(255,255,255,0.8)',
                borderColor: 'rgba(0, 188, 212, 0.3)',
                borderWidth: 1,
                padding: 12,
                displayColors: true
            }
        },
        scales: {
            x: {
                grid: { color: 'rgba(255,255,255,0.05)' },
                ticks: { color: 'rgba(255,255,255,0.6)' }
            },
            y: {
                grid: { color: 'rgba(255,255,255,0.05)' },
                ticks: { color: 'rgba(255,255,255,0.6)' }
            }
        }
    };

    // ========== CHART 1: Deal Activity Trend (Stock-like Line Chart with Zoom) ==========
    const dealCtx = document.getElementById('dealChart')?.getContext('2d');

    // Use daily data for stock-like chart, fallback to monthly
    const dailyData = chartData.daily_deal_activity;
    const weeklyData = chartData.weekly_deal_activity;
    const monthlyData = chartData.monthly_deal_activity;

    if (dealCtx && (dailyData || monthlyData)) {
        // Select data based on time range
        let chartLabels, chartValues, chartTotalValues, ytdDeals, ytdValue;

        if (timeRange === '3m' && dailyData) {
            // Last 30 days for 3m view - daily granularity
            chartLabels = dailyData.labels.slice(-30);
            chartValues = dailyData.deal_counts.slice(-30);
            chartTotalValues = dailyData.total_values.slice(-30);
        } else if (timeRange === '6m' && dailyData) {
            // Last 60 days - daily granularity
            chartLabels = dailyData.labels.slice(-60);
            chartValues = dailyData.deal_counts.slice(-60);
            chartTotalValues = dailyData.total_values.slice(-60);
        } else if (dailyData) {
            // Full 90 days - daily granularity (12m view)
            chartLabels = dailyData.labels;
            chartValues = dailyData.deal_counts;
            chartTotalValues = dailyData.total_values;
        } else {
            // Fallback to monthly
            chartLabels = monthlyData.labels;
            chartValues = monthlyData.deal_counts;
            chartTotalValues = monthlyData.total_values;
        }

        ytdDeals = dailyData?.total_deals || monthlyData?.total_deals || 0;
        ytdValue = dailyData?.total_value || monthlyData?.total_value || 0;

        dealChart = new Chart(dealCtx, {
            type: 'line',
            data: {
                labels: chartLabels,
                datasets: [
                    {
                        label: 'Deal Count',
                        data: chartValues,
                        borderColor: '#00bcd4',
                        backgroundColor: 'rgba(0, 188, 212, 0.1)',
                        fill: true,
                        tension: 0,  // NO smoothing - pure stock-like jagged lines
                        pointBackgroundColor: '#00bcd4',
                        pointBorderColor: 'transparent',
                        pointRadius: 1,  // Small points for dense data
                        pointHoverRadius: 5,
                        borderWidth: 1.5,
                        yAxisID: 'y'
                    },
                    {
                        label: 'Total Value ($B)',
                        data: chartTotalValues,
                        borderColor: '#ff6b8a',
                        backgroundColor: 'transparent',
                        borderDash: [3, 3],
                        tension: 0,  // NO smoothing
                        pointBackgroundColor: '#ff6b8a',
                        pointBorderColor: 'transparent',
                        pointRadius: 0,  // No points for cleaner look
                        pointHoverRadius: 4,
                        borderWidth: 1.5,
                        yAxisID: 'y1'
                    }
                ]
            },
            options: {
                ...commonOptions,
                interaction: {
                    mode: 'index',
                    intersect: false
                },
                plugins: {
                    ...commonOptions.plugins,
                    legend: { display: true, position: 'top', labels: { color: 'rgba(255,255,255,0.8)', font: { size: 10 } } },
                    title: {
                        display: true,
                        text: `YTD Total: ${ytdDeals} deals | $${ytdValue}B`,
                        color: 'rgba(255,255,255,0.6)',
                        font: { size: 11 }
                    },
                    zoom: {
                        pan: { enabled: true, mode: 'x' },
                        zoom: {
                            wheel: { enabled: true },
                            pinch: { enabled: true },
                            mode: 'x',
                            onZoomComplete: ({ chart }) => chart.update('none')
                        }
                    }
                },
                scales: {
                    ...commonOptions.scales,
                    x: {
                        grid: { color: 'rgba(255,255,255,0.03)' },
                        ticks: {
                            color: 'rgba(255,255,255,0.5)',
                            maxRotation: 45,
                            autoSkip: true,
                            maxTicksLimit: 15
                        }
                    },
                    y: {
                        type: 'linear',
                        display: true,
                        position: 'left',
                        grid: { color: 'rgba(255,255,255,0.05)' },
                        ticks: { color: '#00bcd4' },
                        title: { display: true, text: 'Daily Deals', color: '#00bcd4' }
                    },
                    y1: {
                        type: 'linear',
                        display: true,
                        position: 'right',
                        grid: { drawOnChartArea: false },
                        ticks: { color: '#ff6b8a' },
                        title: { display: true, text: 'Value ($B)', color: '#ff6b8a' }
                    }
                }
            }
        });
    }

    // ========== CHART 2: Deal Type Distribution (Doughnut) ==========
    const sectorCtx = document.getElementById('sectorChart')?.getContext('2d');
    if (sectorCtx && chartData.deal_type_distribution) {
        const dtd = chartData.deal_type_distribution;
        sectorChart = new Chart(sectorCtx, {
            type: 'doughnut',
            data: {
                labels: dtd.labels.map((l, i) => `${l} (${dtd.counts[i]})`),
                datasets: [{
                    data: dtd.percentages,
                    backgroundColor: ['#00bcd4', '#ff6b8a', '#FFD700', '#4CAF50', '#9c27b0', '#FF9800'],
                    borderColor: 'rgba(26, 18, 37, 0.8)',
                    borderWidth: 2,
                    hoverOffset: 10
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                cutout: '60%',
                plugins: {
                    legend: { position: 'right', labels: { color: 'rgba(255,255,255,0.8)', font: { size: 10 }, padding: 15 } },
                    tooltip: {
                        callbacks: {
                            label: (ctx) => ` ${ctx.parsed}% of deals`
                        }
                    }
                }
            }
        });
    }

    // ========== CHART 3: Deal Size Distribution (Bar) ==========
    const dealSizeCtx = document.getElementById('dealSizeChart')?.getContext('2d');
    if (dealSizeCtx && chartData.deal_size_distribution) {
        const dsd = chartData.deal_size_distribution;
        dealSizeChart = new Chart(dealSizeCtx, {
            type: 'bar',
            data: {
                labels: dsd.ranges,
                datasets: [{
                    label: 'Number of Deals',
                    data: dsd.counts,
                    backgroundColor: dsd.counts.map((_, i) => {
                        const colors = ['#4CAF50', '#8BC34A', '#CDDC39', '#FFD700', '#FF9800', '#ff6b8a'];
                        return colors[i % colors.length];
                    }),
                    borderRadius: 6,
                    barThickness: 40
                }]
            },
            options: {
                ...commonOptions,
                indexAxis: 'y',
                plugins: {
                    ...commonOptions.plugins,
                    legend: { display: false },
                    title: {
                        display: true,
                        text: `Avg Deal Size: $${dsd.avg_deal_size}M | Median: $${dsd.median_deal_size}M`,
                        color: 'rgba(255,255,255,0.6)',
                        font: { size: 11 }
                    },
                    tooltip: {
                        callbacks: {
                            afterLabel: (ctx) => `${dsd.percentages[ctx.dataIndex]}% of total`
                        }
                    }
                }
            }
        });
    }

    // ========== CHART 4: YoY Comparison (Grouped Bar) ==========
    const yoyCtx = document.getElementById('yoyChart')?.getContext('2d');
    if (yoyCtx && chartData.yoy_comparison) {
        const yoy = chartData.yoy_comparison;
        yoyChart = new Chart(yoyCtx, {
            type: 'bar',
            data: {
                labels: yoy.quarters,
                datasets: [
                    {
                        label: yoy.current_year,
                        data: yoy.current_values,
                        backgroundColor: 'rgba(0, 188, 212, 0.8)',
                        borderColor: '#00bcd4',
                        borderWidth: 1,
                        borderRadius: 4
                    },
                    {
                        label: yoy.previous_year,
                        data: yoy.previous_values,
                        backgroundColor: 'rgba(255, 107, 138, 0.5)',
                        borderColor: '#ff6b8a',
                        borderWidth: 1,
                        borderRadius: 4
                    }
                ]
            },
            options: {
                ...commonOptions,
                plugins: {
                    ...commonOptions.plugins,
                    legend: { display: true, position: 'top' },
                    title: {
                        display: true,
                        text: `YoY Change: ${yoy.yoy_change}`,
                        color: yoy.yoy_change.startsWith('+') ? '#4CAF50' : '#ff6b8a',
                        font: { size: 12, weight: 'bold' }
                    }
                }
            }
        });
    }

    // ========== CHART 5: Valuation Multiples Radar ==========
    const radarCtx = document.getElementById('valuationRadarChart')?.getContext('2d');
    if (radarCtx && chartData.valuation_multiples) {
        const vm = chartData.valuation_multiples;
        valuationRadarChart = new Chart(radarCtx, {
            type: 'radar',
            data: {
                labels: vm.sectors,
                datasets: [
                    {
                        label: 'EV/Revenue',
                        data: vm.ev_revenue,
                        borderColor: '#00bcd4',
                        backgroundColor: 'rgba(0, 188, 212, 0.2)',
                        pointBackgroundColor: '#00bcd4',
                        pointRadius: 4
                    },
                    {
                        label: 'EV/EBITDA',
                        data: vm.ev_ebitda,
                        borderColor: '#ff6b8a',
                        backgroundColor: 'rgba(255, 107, 138, 0.2)',
                        pointBackgroundColor: '#ff6b8a',
                        pointRadius: 4
                    },
                    {
                        label: 'P/E Ratio',
                        data: vm.pe_ratio,
                        borderColor: '#FFD700',
                        backgroundColor: 'rgba(255, 215, 0, 0.2)',
                        pointBackgroundColor: '#FFD700',
                        pointRadius: 4
                    }
                ]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    r: {
                        angleLines: { color: 'rgba(255,255,255,0.1)' },
                        grid: { color: 'rgba(255,255,255,0.1)' },
                        pointLabels: { color: 'rgba(255,255,255,0.8)', font: { size: 10 } },
                        ticks: { color: 'rgba(255,255,255,0.5)', backdropColor: 'transparent' }
                    }
                },
                plugins: {
                    legend: { position: 'bottom', labels: { color: 'rgba(255,255,255,0.8)', font: { size: 10 }, padding: 15 } }
                }
            }
        });
    }

    // ========== CHART 6: Sector Performance Index (Area) ==========
    const perfCtx = document.getElementById('sectorPerformanceChart')?.getContext('2d');
    if (perfCtx && chartData.sector_performance) {
        const sp = chartData.sector_performance;
        sectorPerformanceChart = new Chart(perfCtx, {
            type: 'line',
            data: {
                labels: sp.months,
                datasets: sp.sectors.map((sector, i) => ({
                    label: sector,
                    data: sp.indices[i],
                    borderColor: ['#00bcd4', '#ff6b8a', '#FFD700', '#4CAF50', '#9c27b0'][i],
                    backgroundColor: `rgba(${[
                        '0, 188, 212', '255, 107, 138', '255, 215, 0', '76, 175, 80', '156, 39, 176'
                    ][i]}, 0.1)`,
                    fill: true,
                    tension: 0.3,
                    pointRadius: 2
                }))
            },
            options: {
                ...commonOptions,
                plugins: {
                    ...commonOptions.plugins,
                    legend: { position: 'bottom', labels: { color: 'rgba(255,255,255,0.8)', font: { size: 9 }, boxWidth: 12 } },
                    title: {
                        display: true,
                        text: 'M&A Activity Index (Base: 100)',
                        color: 'rgba(255,255,255,0.6)',
                        font: { size: 11 }
                    }
                }
            }
        });
    }

    // ========== CHART 7: Regional Deal Flow (Horizontal Bar) ==========
    const regionalCtx = document.getElementById('regionalFlowChart')?.getContext('2d');
    if (regionalCtx && chartData.regional_deal_flow) {
        const rdf = chartData.regional_deal_flow;
        regionalFlowChart = new Chart(regionalCtx, {
            type: 'bar',
            data: {
                labels: rdf.regions,
                datasets: [{
                    label: 'Deal Value ($B)',
                    data: rdf.values,
                    backgroundColor: rdf.regions.map((_, i) => {
                        const colors = ['#00bcd4', '#ff6b8a', '#FFD700', '#4CAF50', '#9c27b0', '#FF9800'];
                        return colors[i % colors.length];
                    }),
                    borderRadius: 4,
                    barThickness: 25
                }]
            },
            options: {
                ...commonOptions,
                indexAxis: 'y',
                plugins: {
                    ...commonOptions.plugins,
                    legend: { display: false },
                    tooltip: {
                        callbacks: {
                            afterLabel: (ctx) => `${rdf.deal_counts[ctx.dataIndex]} deals | ${rdf.growth[ctx.dataIndex]} YoY`
                        }
                    }
                }
            }
        });
    }

    // ========== CHART 8: Weekly Activity (Bar) ==========
    const weeklyCtx = document.getElementById('weeklyActivityChart')?.getContext('2d');
    if (weeklyCtx && chartData.weekly_activity) {
        const wa = chartData.weekly_activity;
        weeklyActivityChart = new Chart(weeklyCtx, {
            type: 'bar',
            data: {
                labels: wa.weeks,
                datasets: [
                    {
                        label: 'Announcements',
                        data: wa.announcements,
                        backgroundColor: 'rgba(0, 188, 212, 0.8)',
                        borderRadius: 4,
                        stack: 'stack0'
                    },
                    {
                        label: 'Closings',
                        data: wa.closings,
                        backgroundColor: 'rgba(76, 175, 80, 0.8)',
                        borderRadius: 4,
                        stack: 'stack0'
                    }
                ]
            },
            options: {
                ...commonOptions,
                plugins: {
                    ...commonOptions.plugins,
                    legend: { display: true, position: 'top' },
                    title: {
                        display: true,
                        text: `Avg Weekly: ${wa.avg_weekly} deals`,
                        color: 'rgba(255,255,255,0.6)',
                        font: { size: 11 }
                    }
                },
                scales: {
                    ...commonOptions.scales,
                    x: {
                        ...commonOptions.scales.x,
                        stacked: true
                    },
                    y: {
                        ...commonOptions.scales.y,
                        stacked: true
                    }
                }
            }
        });
    }
}

// Generate comprehensive chart data when not available from API
function generateAllChartData(liveData, sector) {
    const currentMonth = new Date().getMonth();
    const currentYear = new Date().getFullYear();
    const allMonths = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

    // Use live metrics if available for realistic values
    const metrics = liveData?.metrics || {};
    const baseDealVolume = parseInt(String(metrics.deal_volume || '1800').replace(/,/g, '')) || 1800;
    const monthlyAvg = Math.round(baseDealVolume / 12);

    // Generate monthly deal counts with realistic variation
    const dealCounts = [];
    const totalValues = [];
    for (let i = 0; i <= currentMonth; i++) {
        const seasonality = 1 + Math.sin((i - 3) * Math.PI / 6) * 0.2;
        const randomness = 0.85 + Math.random() * 0.3;
        const count = Math.round(monthlyAvg * seasonality * randomness);
        dealCounts.push(count);
        totalValues.push(Math.round(count * (25 + Math.random() * 20)) / 10); // $25-45M avg deal size
    }

    return {
        monthly_deal_activity: {
            labels: allMonths.slice(0, currentMonth + 1),
            deal_counts: dealCounts,
            total_values: totalValues,
            total_deals: dealCounts.reduce((a, b) => a + b, 0),
            total_value: Math.round(totalValues.reduce((a, b) => a + b, 0) * 10) / 10
        },
        deal_type_distribution: {
            labels: ['PE/VC', 'Strategic', 'Cross-Border', 'Consolidation', 'Carve-out', 'SPAC'],
            counts: [412, 328, 245, 156, 89, 42],
            percentages: [32.4, 25.8, 19.3, 12.3, 7.0, 3.2]
        },
        deal_size_distribution: {
            ranges: ['<$50M', '$50-100M', '$100-250M', '$250-500M', '$500M-1B', '>$1B'],
            counts: [485, 312, 234, 145, 78, 34],
            percentages: [37.7, 24.3, 18.2, 11.3, 6.1, 2.4],
            avg_deal_size: 185,
            median_deal_size: 125
        },
        yoy_comparison: {
            quarters: ['Q1', 'Q2', 'Q3', 'Q4'],
            current_year: currentYear.toString(),
            previous_year: (currentYear - 1).toString(),
            current_values: [425, 512, 478, currentMonth >= 9 ? 495 : null].filter(v => v !== null),
            previous_values: [398, 445, 462, 488],
            yoy_change: '+8.5%'
        },
        valuation_multiples: {
            sectors: ['Technology', 'Healthcare', 'Industrial', 'Consumer', 'Financial', 'Energy'],
            ev_revenue: [4.2, 3.8, 1.8, 2.1, 2.5, 1.5],
            ev_ebitda: [18.5, 14.2, 9.8, 11.5, 10.2, 7.5],
            pe_ratio: [28, 22, 15, 18, 12, 10]
        },
        sector_performance: {
            months: allMonths.slice(0, currentMonth + 1),
            sectors: ['Tech', 'Healthcare', 'Industrial', 'Consumer', 'Financial'],
            indices: [
                dealCounts.map((_, i) => 100 + i * 5 + Math.random() * 10),
                dealCounts.map((_, i) => 100 + i * 3 + Math.random() * 8),
                dealCounts.map((_, i) => 100 + i * 2 + Math.random() * 6),
                dealCounts.map((_, i) => 100 + i * 1.5 + Math.random() * 5),
                dealCounts.map((_, i) => 100 + i * 1 + Math.random() * 4)
            ]
        },
        regional_deal_flow: {
            regions: ['North America', 'Europe', 'Asia-Pacific', 'Middle East', 'Latin America', 'Africa'],
            values: [285, 165, 145, 45, 28, 12],
            deal_counts: [892, 524, 478, 145, 89, 38],
            growth: ['+12%', '+8%', '+15%', '+22%', '+5%', '+18%']
        },
        weekly_activity: {
            weeks: ['W1', 'W2', 'W3', 'W4', 'W5', 'W6', 'W7', 'W8'],
            announcements: [42, 38, 45, 52, 48, 55, 51, 58],
            closings: [28, 32, 35, 38, 42, 45, 48, 52],
            avg_weekly: 45
        }
    };
}

function getDefaultChartData(sector) {
    const baseData = {
        'technology': [85, 92, 78, 105, 112, 98, 125, 138, 145, 152, 148, 165],
        'healthcare': [45, 52, 48, 62, 58, 65, 72, 78, 82, 88, 85, 92],
        'manufacturing': [38, 42, 45, 48, 52, 48, 55, 58, 52, 48, 55, 62],
        'logistics': [28, 32, 35, 42, 48, 52, 58, 62, 68, 72, 75, 82],
        'all': [180, 195, 185, 220, 245, 235, 268, 285, 298, 312, 305, 342]
    };
    return baseData[sector] || baseData['all'];
}

// Fallback loader for when live data fails
async function loadFallbackMarketData(sector, timeRange) {
    console.log('⚠ Using fallback market data loaders');

    // Use individual API calls as fallback
    try {
        const metricsRes = await fetch(`${API_BASE}/api/v1/market-metrics?sector=${sector}`);
        const metrics = await metricsRes.json();
        renderMarketMetrics(metrics);
    } catch (e) {
        console.error('Fallback metrics failed:', e);
    }

    await loadMarketCharts(sector, timeRange);
}

// Old hardcoded loadMarketTrends removed - using live renderMarketTrends instead

async function loadMarketNews(sector = 'all', forceRefresh = false) {
    const container = document.getElementById('marketNews');
    if (!container) {
        console.error('Market news container not found');
        return;
    }

    // Skip if already loaded and not forcing refresh
    if (container.dataset.loaded === "true" && container.dataset.sector === sector && !forceRefresh) {
        console.log('Market news already loaded for this sector');
        return;
    }

    console.log(`🔍 Fetching market news for sector: ${sector}...`);

    // Show loading state
    container.innerHTML = `
        <div class="loading-placeholder" style="grid-column: 1/-1; text-align: center; color: var(--text-muted); padding: 3rem;">
            <div class="spinner" style="width: 40px; height: 40px; border: 3px solid rgba(255,255,255,0.1); border-top-color: #00bcd4; border-radius: 50%; animation: spin 1s linear infinite; margin: 0 auto 1rem;"></div>
            <p>Searching ${sector === 'all' ? 'global' : sector} M&A news...</p>
        </div>
    `;

    try {
        // Build sector-specific query
        const sectorQueries = {
            'technology': 'technology IT software M&A acquisitions deals 2026',
            'healthcare': 'healthcare pharma biotech M&A acquisitions deals India 2026',
            'manufacturing': 'manufacturing industrial M&A acquisitions deals India 2026',
            'logistics': 'logistics supply chain M&A acquisitions deals India 2026',
            'financial': 'fintech financial services M&A acquisitions deals India 2026',
            'entertainment': 'media entertainment OTT M&A acquisitions deals India 2026',
            'ecommerce': 'ecommerce retail D2C M&A acquisitions deals India 2026',
            'automotive': 'automotive EV electric vehicle M&A acquisitions deals India 2026',
            'all': 'M&A mergers acquisitions deals India 2026'
        };

        const query = sectorQueries[sector] || sectorQueries['all'];

        const res = await fetch(`${API_BASE}/api/v1/market-news?query=${encodeURIComponent(query)}`, {
            method: 'GET',
            headers: { 'Accept': 'application/json' }
        });

        if (!res.ok) {
            throw new Error(`HTTP ${res.status}: ${res.statusText}`);
        }

        const data = await res.json();
        console.log('✅ Received news data:', data);

        if (!data.news || data.news.length === 0) {
            container.innerHTML = `
                <div style="grid-column: 1/-1; text-align: center; color: var(--text-muted); padding: 3rem;">
                    <p>📭 No market news available for this sector.</p>
                    <button onclick="loadMarketNews('${sector}', true)" class="btn btn-secondary" style="margin-top: 1rem;">Retry</button>
                </div>
            `;
            return;
        }

        container.innerHTML = '';
        data.news.forEach((item, index) => {
            const card = document.createElement('div');
            card.className = 'news-card';
            card.style.animationDelay = `${index * 0.1}s`;

            // Format date nicely
            let dateStr = item.date;
            try {
                const d = new Date(item.date);
                if (!isNaN(d)) {
                    dateStr = d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
                }
            } catch (e) { }

            card.innerHTML = `
                <span class="news-source">${item.source || 'NEWS'} • ${dateStr}</span>
                <h3 class="news-title">${item.title || 'Untitled'}</h3>
                <p class="news-summary">${item.summary || 'No summary available.'}</p>
                <a href="${item.url || '#'}" target="_blank" class="news-link">Read Full Article →</a>
            `;
            container.appendChild(card);
        });

        container.dataset.loaded = "true";
        container.dataset.sector = sector;

        // Update news count
        const newsCountEl = document.getElementById('newsCount');
        if (newsCountEl) {
            newsCountEl.textContent = `${data.news.length} articles`;
            newsCountEl.style.color = '#4CAF50';
        }

        console.log(`✅ Loaded ${data.news.length} news items for ${sector}`);

    } catch (e) {
        console.error('❌ Failed to load market news:', e);

        // Update news count to show error
        const newsCountEl = document.getElementById('newsCount');
        if (newsCountEl) {
            newsCountEl.textContent = 'Error';
            newsCountEl.style.color = '#ff6b8a';
        }

        container.innerHTML = `
            <div style="grid-column: 1/-1; text-align: center; color: #ff6b8a; padding: 3rem;">
                <p>❌ Failed to load market news</p>
                <p style="color: rgba(255,255,255,0.5); font-size: 0.9rem; margin-top: 0.5rem;">${e.message}</p>
                <button onclick="loadMarketNews('${sector}', true)" class="btn btn-secondary" style="margin-top: 1rem;">Retry</button>
            </div>
        `;
    }
}

// ============================================
// Enhanced Market Intel Functions (Now using live data)
// Old hardcoded functions removed - using live render functions above
// ============================================

function updateDealChart() {
    // Get time range from select element
    const timeSelect = document.getElementById('chartTimeRange');
    const range = timeSelect?.value || '12m';

    // Reload charts with new time range
    const sector = document.getElementById('marketSectorFilter')?.value || 'all';
    loadMarketCharts(sector, range);
}

function loadJobDetails(job) {
    if (job.status === 'completed') {
        currentJobId = job.job_id;
        showResult({ result: job.result });
        // Switch to generator
        switchTab('generator', document.querySelector('.nav-tab'));
    }
}

async function previewCitation(jobId) {
    try {
        const res = await fetch(`${API_BASE}/api/v1/preview/${jobId}/citation`);
        if (!res.ok) throw new Error("Metadata only");
        const data = await res.json();

        // Simple alert for now as requested for "preview"
        // Better: create a modal
        showPreviewModal("Citation Preview", data.content);

    } catch (e) {
        showNotification("Preview unavailable. Please download.", "warning");
    }
}

function showPreviewModal(title, content) {
    // Check if modal exists
    let modal = document.getElementById('previewModal');
    if (!modal) {
        modal = document.createElement('div');
        modal.id = 'previewModal';
        modal.style.cssText = `
            position: fixed; top: 0; left: 0; width: 100%; height: 100%;
            background: rgba(0,0,0,0.8); z-index: 2000;
            display: flex; align-items: center; justify-content: center;
        `;
        modal.innerHTML = `
            <div style="background: #1a1225; padding: 2rem; border-radius: 16px; border: 1px solid rgba(255,255,255,0.1); max-width: 600px; width: 90%; max-height: 80vh; overflow-y: auto;">
                <h2 id="modalTitle" style="margin-bottom: 1rem;"></h2>
                <div id="modalContent" style="white-space: pre-wrap; font-family: monospace; color: #ccc; background: rgba(0,0,0,0.3); padding: 1rem; border-radius: 8px;"></div>
                <button onclick="document.getElementById('previewModal').style.display='none'" class="btn btn-secondary" style="margin-top: 1rem; width: 100%;">Close</button>
            </div>
        `;
        document.body.appendChild(modal);
    }

    document.getElementById('modalTitle').textContent = title;
    // Render basic markdown if possible? For now plain text
    document.getElementById('modalContent').textContent = content;
    modal.style.display = 'flex';
}

// ============================================
// Slide Preview Functions
// ============================================

async function fetchAccurateSlideCounts(jobId) {
    try {
        const response = await fetch(`${API_BASE}/api/v1/preview/${jobId}/slides`);
        if (!response.ok) return;

        const data = await response.json();

        // Update with accurate counts from actual PPT file
        document.getElementById('resultSlides').textContent = data.total_slides || '5';
        document.getElementById('resultImages').textContent = data.total_images || '0';

        console.log(`📊 Accurate PPT counts: ${data.total_slides} slides, ${data.total_images} images (${data.total_charts || 0} charts)`);
    } catch (error) {
        console.warn('Could not fetch accurate slide counts:', error);
        document.getElementById('resultSlides').textContent = '5';
        document.getElementById('resultImages').textContent = '~';
    }
}

async function loadSlidePreviewCarousel(jobId) {
    const carousel = document.getElementById('slidesCarousel');
    if (!carousel) return;

    carousel.innerHTML = `
        <div style="display: flex; align-items: center; gap: 1rem; padding: 2rem; color: var(--text-secondary);">
            <div class="spinner" style="width: 24px; height: 24px;"></div>
            <span>Loading slide previews...</span>
        </div>
    `;

    try {
        const response = await fetch(`${API_BASE}/api/v1/preview/${jobId}/slides`);
        if (!response.ok) throw new Error('Preview not available');

        const data = await response.json();
        const slides = data.slides || [];

        if (slides.length === 0) {
            carousel.innerHTML = `
                <div style="padding: 2rem; color: var(--text-secondary); text-align: center;">
                    <p>📄 No slide preview available. Click "Preview Slides" for full view.</p>
                </div>
            `;
            return;
        }

        // Render visual mini-slides in carousel
        carousel.innerHTML = slides.map((slide, idx) => `
            <div class="slide-card" onclick="openSlidePreviewModal('${jobId}', ${idx})" 
                 style="min-width: 200px; max-width: 240px; background: linear-gradient(145deg, #1B365D, #0D2137); border-radius: 10px; overflow: hidden; cursor: pointer; transition: all 0.3s ease; box-shadow: 0 4px 16px rgba(0,0,0,0.3);">
                
                <!-- Mini Slide Visual -->
                <div style="aspect-ratio: 16/9; background: #1B365D; padding: 0.75rem; position: relative;">
                    <!-- Title -->
                    <div style="color: white; font-size: 0.7rem; font-weight: bold; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; padding-bottom: 0.3rem; border-bottom: 1px solid #00BFB3;">
                        ${escapeHtml((slide.title || 'Slide ' + slide.slide_number).substring(0, 25))}
                    </div>
                    
                    <!-- Content indicators -->
                    <div style="display: flex; gap: 0.5rem; margin-top: 0.5rem; flex-wrap: wrap;">
                        ${slide.has_chart ? '<div style="background: rgba(0,191,179,0.3); padding: 0.2rem 0.4rem; border-radius: 4px; font-size: 0.9rem;">📊</div>' : ''}
                        ${slide.has_image ? '<div style="background: rgba(232,75,138,0.3); padding: 0.2rem 0.4rem; border-radius: 4px; font-size: 0.9rem;">🖼️</div>' : ''}
                        ${slide.has_table ? '<div style="background: rgba(245,166,35,0.3); padding: 0.2rem 0.4rem; border-radius: 4px; font-size: 0.9rem;">📋</div>' : ''}
                    </div>
                    
                    <!-- Mini footer -->
                    <div style="position: absolute; bottom: 0; left: 0; right: 0; background: #0D2137; height: 12px;"></div>
                </div>
                
                <!-- Slide number badge -->
                <div style="padding: 0.5rem; background: rgba(0,0,0,0.2); display: flex; justify-content: space-between; align-items: center;">
                    <span style="background: #E84B8A; color: white; padding: 0.15rem 0.5rem; border-radius: 12px; font-size: 0.65rem; font-weight: bold;">
                        Slide ${slide.slide_number}
                    </span>
                    <span style="color: #00BFB3; font-size: 0.6rem;">Click to view</span>
                </div>
            </div>
        `).join('');

        // Add hover effects
        carousel.querySelectorAll('.slide-card').forEach(card => {
            card.addEventListener('mouseenter', () => {
                card.style.transform = 'translateY(-4px)';
                card.style.boxShadow = '0 8px 24px rgba(0,191,179,0.4)';
            });
            card.addEventListener('mouseleave', () => {
                card.style.transform = 'translateY(0)';
                card.style.boxShadow = '0 4px 16px rgba(0,0,0,0.3)';
            });
        });

    } catch (error) {
        console.error('Slide preview error:', error);
        carousel.innerHTML = `
            <div style="padding: 2rem; color: var(--text-secondary); text-align: center;">
                <p>⚠️ Slide preview unavailable.</p>
                <button onclick="loadSlidePreviewCarousel('${jobId}')" class="btn btn-secondary" style="margin-top: 1rem;">
                    🔄 Retry
                </button>
            </div>
        `;
    }
}

async function openSlidePreviewModal(jobId, highlightIndex = null) {
    // Create or get the slide preview modal
    let modal = document.getElementById('slidePreviewModal');
    if (!modal) {
        modal = document.createElement('div');
        modal.id = 'slidePreviewModal';
        modal.className = 'preview-modal';
        modal.innerHTML = `
            <div class="preview-modal-content">
                <div class="preview-modal-header">
                    <h2>📑 Presentation Preview</h2>
                    <button class="btn-close" onclick="closeSlidePreviewModal()">✕</button>
                </div>
                <div class="preview-modal-body" id="slideModalBody">
                    <div style="display: flex; align-items: center; justify-content: center; gap: 1rem; padding: 3rem; color: var(--text-secondary);">
                        <div class="spinner"></div>
                        <span>Loading slides...</span>
                    </div>
                </div>
                <div class="preview-modal-footer">
                    <button class="btn btn-secondary" onclick="closeSlidePreviewModal()">Close</button>
                    <button class="btn btn-primary" onclick="downloadPPT('${jobId}')">⬇️ Download PPT</button>
                </div>
            </div>
        `;
        document.body.appendChild(modal);
    }

    modal.style.display = 'flex';
    const modalBody = document.getElementById('slideModalBody');

    try {
        const response = await fetch(`${API_BASE}/api/v1/preview/${jobId}/slides`);
        if (!response.ok) throw new Error('Preview not available');

        const data = await response.json();
        const slides = data.slides || [];

        if (slides.length === 0) {
            modalBody.innerHTML = `
                <div style="text-align: center; padding: 3rem; color: var(--text-secondary);">
                    <p style="font-size: 3rem;">📄</p>
                    <p>No slides found in this presentation.</p>
                </div>
            `;
            return;
        }

        // Render slide cards with thumbnail placeholders
        modalBody.innerHTML = `
            <div class="slides-visual-grid" style="display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 1.5rem; padding: 1rem;">
                ${slides.map((slide, idx) => `
                    <div class="visual-slide-card ${highlightIndex === idx ? 'highlighted' : ''}" 
                         id="previewSlide${idx}"
                         style="background: linear-gradient(145deg, #1B365D, #0D2137); border-radius: 12px; overflow: hidden; box-shadow: 0 8px 32px rgba(0,0,0,0.3); transition: transform 0.3s ease;">
                        
                        <!-- Thumbnail Container -->
                        <div class="slide-thumbnail-container" 
                             id="thumbnail${idx}"
                             style="aspect-ratio: 16/9; background: #1B365D; position: relative; min-height: 180px; display: flex; align-items: center; justify-content: center; overflow: hidden;">
                            <div class="thumbnail-loader" style="color: #888; text-align: center;">
                                <div class="mini-spinner" style="margin: 0 auto 0.5rem;"></div>
                                <span style="font-size: 0.7rem;">Loading slide ${slide.slide_number}...</span>
                            </div>
                        </div>
                        
                        <!-- Slide Info Bar -->
                        <div style="padding: 0.75rem 1rem; background: rgba(0,0,0,0.3); display: flex; justify-content: space-between; align-items: center;">
                            <div style="display: flex; align-items: center; gap: 0.5rem;">
                                <span style="background: #E84B8A; color: white; padding: 0.25rem 0.75rem; border-radius: 20px; font-size: 0.75rem; font-weight: bold;">
                                    Slide ${slide.slide_number}
                                </span>
                                ${slide.has_chart ? '<span style="font-size: 0.8rem;" title="Contains chart">📊</span>' : ''}
                                ${slide.has_image ? '<span style="font-size: 0.8rem;" title="Contains images">🖼️</span>' : ''}
                                ${slide.has_table ? '<span style="font-size: 0.8rem;" title="Contains table">📋</span>' : ''}
                            </div>
                            <span style="color: #00BFB3; font-size: 0.65rem;">${escapeHtml((slide.title || '').substring(0, 20))}</span>
                        </div>
                    </div>
                `).join('')}
            </div>
        `;

        // Fetch and load actual thumbnails for each slide
        slides.forEach(async (slide, idx) => {
            const container = document.getElementById(`thumbnail${idx}`);
            if (!container) return;

            try {
                const thumbResponse = await fetch(`${API_BASE}/api/v1/preview/${jobId}/slide-thumbnail/${slide.slide_number}`);
                if (thumbResponse.ok) {
                    const thumbData = await thumbResponse.json();
                    if (thumbData.thumbnail) {
                        container.innerHTML = `
                            <img src="${thumbData.thumbnail}" 
                                 alt="Slide ${slide.slide_number}" 
                                 style="width: 100%; height: 100%; object-fit: cover;"
                            />
                        `;
                    }
                } else {
                    // Fallback to text preview
                    container.innerHTML = `
                        <div style="padding: 1rem; color: #ccc; text-align: left; width: 100%;">
                            <div style="font-weight: bold; margin-bottom: 0.5rem; color: white; border-bottom: 2px solid #00BFB3; padding-bottom: 0.3rem;">
                                ${escapeHtml(slide.title || 'Slide ' + slide.slide_number)}
                            </div>
                            <div style="font-size: 0.7rem; color: #aaa; max-height: 120px; overflow: hidden;">
                                ${(slide.content || []).slice(0, 3).map(item => `• ${escapeHtml(item.substring(0, 50))}...`).join('<br>')}
                            </div>
                        </div>
                    `;
                }
            } catch (err) {
                console.warn(`Failed to load thumbnail for slide ${slide.slide_number}:`, err);
                container.innerHTML = `
                    <div style="padding: 1rem; color: #ccc; text-align: center;">
                        <div style="font-size: 2rem; margin-bottom: 0.5rem;">📄</div>
                        <div style="font-size: 0.8rem;">Slide ${slide.slide_number}</div>
                    </div>
                `;
            }
        });

        // Add hover effects
        document.querySelectorAll('.visual-slide-card').forEach(card => {
            card.addEventListener('mouseenter', () => {
                card.style.transform = 'scale(1.02)';
                card.style.boxShadow = '0 12px 48px rgba(0,191,179,0.3)';
            });
            card.addEventListener('mouseleave', () => {
                card.style.transform = 'scale(1)';
                card.style.boxShadow = '0 8px 32px rgba(0,0,0,0.3)';
            });
        });
    } catch (error) {
        console.error('Slide preview modal error:', error);
        modalBody.innerHTML = `
            <div style="text-align: center; padding: 3rem; color: var(--text-secondary);">
                <p style="font-size: 3rem;">⚠️</p>
                <p>Failed to load slide preview.</p>
                <p style="font-size: 0.9rem; margin-top: 0.5rem;">The presentation file may not be generated yet.</p>
                <button onclick="openSlidePreviewModal('${jobId}', ${highlightIndex})" class="btn btn-secondary" style="margin-top: 1rem;">
                    🔄 Retry
                </button>
            </div>
        `;
    }
}

function closeSlidePreviewModal() {
    const modal = document.getElementById('slidePreviewModal');
    if (modal) {
        modal.style.display = 'none';
    }
}

function openFullPreview() {
    // Alias for openSlidePreviewModal with current job
    if (currentJobId) {
        openSlidePreviewModal(currentJobId);
    } else {
        showNotification('No presentation available to preview', 'warning');
    }
}

function closePreviewModal() {
    const modal = document.getElementById('previewModal');
    if (modal) {
        modal.style.display = 'none';
    }
    closeSlidePreviewModal();
}

// ============================================
// Fallback Market Data - When API is slow/unavailable
// ============================================

function loadFallbackMarketData(sector, timeRange) {
    console.log('📊 Loading fallback market data for sector:', sector);

    // Generate fallback static data
    const fallbackData = {
        ai_analysis: {
            content: `The ${sector === 'all' ? 'M&A market' : sector + ' sector'} continues to see steady activity. Market conditions remain favorable for strategic transactions.\n\nKey growth drivers are supporting deal flow, with digital transformation and consolidation trends driving acquirer interest.\n\nNote: Live data temporarily unavailable. Please refresh to try again.`,
            generated: false,
            source: 'Offline Mode',
            timestamp: new Date().toISOString()
        },
        ai_predictions: {
            predictions: {
                deal_volume_6m: { forecast: '40-60', change: '+5%', confidence: '65%' },
                valuation_trend: { direction: 'Stable', ev_ebitda_range: '10-15x' },
                hot_subsegments: ['Digital Services', 'Manufacturing', 'Healthcare', 'Fintech']
            }
        },
        stocks: [],
        indices: [],
        news: [],
        top_deals: [],
        ticker: [{ text: '📊 Market data temporarily unavailable - Please refresh', type: 'info' }],
        sector_heatmap: [
            { name: 'Tech', activity: 75, deals: 12, value: '$1.2B' },
            { name: 'Healthcare', activity: 68, deals: 8, value: '$0.9B' },
            { name: 'Financial', activity: 62, deals: 10, value: '$1.5B' },
            { name: 'Manufacturing', activity: 55, deals: 6, value: '$0.7B' },
            { name: 'Consumer', activity: 48, deals: 5, value: '$0.4B' },
            { name: 'Energy', activity: 42, deals: 4, value: '$0.6B' },
            { name: 'Infra', activity: 38, deals: 3, value: '$0.5B' },
            { name: 'Telecom', activity: 35, deals: 3, value: '$0.3B' }
        ],
        geo_distribution: [
            { name: 'North America', pct: 30, value: '$2.1B', color: '#00bcd4' },
            { name: 'Europe', pct: 24, value: '$1.7B', color: '#ff6b8a' },
            { name: 'Asia-Pacific', pct: 32, value: '$2.3B', color: '#4CAF50' },
            { name: 'Middle East', pct: 8, value: '$0.6B', color: '#FFD700' },
            { name: 'Latin America', pct: 6, value: '$0.4B', color: '#9c27b0' }
        ],
        deal_feed: [],
        growth_drivers: ['Digital Transformation', 'Market Consolidation', 'Cost Synergies', 'Geographic Expansion'],
        investment_themes: ['AI & Automation', 'ESG Compliance', 'Supply Chain Resilience', 'Platform Economics'],
        metrics: {
            deal_volume: 85,
            deal_volume_formatted: '85',
            deal_value: '$5.2B',
            total_value_formatted: '$5.2B',
            avg_multiple: '12.5x',
            avg_multiple_formatted: '12.5x'
        },
        sentiment: { score: 65, label: 'Neutral', color: '#FFD700' },
        is_live: false,
        ai_powered: false,
        refresh_time: 'Offline'
    };

    // Update cache with fallback data
    marketDataCache = fallbackData;

    // Render all components with fallback data
    renderAIAnalysis(fallbackData.ai_analysis);
    renderAIPredictions(fallbackData.ai_predictions);
    renderStockPrices(fallbackData.stocks);
    renderMarketIndices(fallbackData.indices);
    renderLiveTicker(fallbackData.ticker);
    renderMarketSentiment(fallbackData.sentiment);
    renderTopDeals(fallbackData.top_deals, sector);
    renderSectorHeatmap(fallbackData.sector_heatmap);
    renderGeoDistribution(fallbackData.geo_distribution);
    renderInvestmentThemes(fallbackData.investment_themes, sector);
    renderLiveDealFeed(fallbackData.deal_feed);
    renderMarketMetrics(fallbackData.metrics);
    renderMarketTrends(fallbackData.growth_drivers, sector);

    // Update time indicator
    const updateTimeEl = document.getElementById('lastUpdateTime');
    if (updateTimeEl) {
        updateTimeEl.textContent = 'Offline Mode - Click Refresh';
    }

    console.log('✅ Fallback data loaded successfully');
}

// Utility functions
function escapeHtml(text) {
    if (!text) return '';
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function truncateText(text, maxLength) {
    if (!text) return '';
    if (text.length <= maxLength) return text;
    return text.substring(0, maxLength) + '...';
}
