document.addEventListener('DOMContentLoaded', () => {
    const fileInput = document.getElementById('pdf-upload');
    const fileListUI = document.getElementById('file-list');
    const auditResults = document.getElementById('audit-results');
    const loadingSpinner = document.getElementById('loading-spinner');
    const noLoadingSpinner = document.getElementById('no-loading-spinner');
    const fileCounter = document.getElementById('file-counter');
    const emptyState = document.getElementById('empty-state');
    const filesSection = document.getElementById('files-section');
    const auditSection = document.getElementById('audit-section');
    const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]').value;

    // --- STATE MANAGEMENT ---
    // This array is now the single source of truth for which files are active.
    let activeFiles = [];
    // Store the current audit data
    let currentAuditData = null;

    // --- EVENT LISTENERS ---

    // Listen for the initial file selection
    fileInput.addEventListener('change', (event) => {
        // Convert FileList to an array and add to our active files
        const newFiles = Array.from(event.target.files);
        addFiles(newFiles);
    });

    // Use event delegation for delete buttons
    fileListUI.addEventListener('click', (event) => {
        if (event.target && event.target.classList.contains('delete-btn')) {
            // Get the unique file ID from the button's data attribute
            const fileIdToRemove = event.target.dataset.fileId;
            removeFile(fileIdToRemove);
        }
    });

    // Save to account button
    document.getElementById('save-to-account').addEventListener('click', async (event) => {
        event.preventDefault();
        if (!currentAuditData) {
            alert('No audit data to save');
            return;
        }

        const auditName = prompt('Enter a name for this audit:', `Audit ${new Date().toLocaleDateString()}`);
        if (!auditName) return;  // User cancelled

        await saveAuditToAccount(auditName);
    });

    // Download as CSV button
    document.getElementById('download-csv').addEventListener('click', (event) => {
        event.preventDefault();
        if (!currentAuditData) {
            alert('No audit data to download');
            return;
        }
        downloadAuditAsCSV();
    });

    // Download as PDF button
    document.getElementById('download-pdf').addEventListener('click', (event) => {
        event.preventDefault();
        if (!currentAuditData) {
            alert('No audit data to download');
            return;
        }
        downloadAuditAsPDF();
    });

    // --- CORE FUNCTIONS ---

    /**
     * Adds new files to the activeFiles array, avoiding duplicates.
     * @param {File[]} newFiles - An array of File objects to add.
     */
    function addFiles(newFiles) {
        // Filter out files that are already in the list by checking their name and size
        const uniqueNewFiles = newFiles.filter(newFile => 
            !activeFiles.some(existingFile => 
                existingFile.name === newFile.name && existingFile.size === newFile.size
            )
        );

        if (uniqueNewFiles.length > 0) {
            activeFiles.push(...uniqueNewFiles);
            updateUIAndProcess();
        }
    }

    /**
     * Removes a file from the activeFiles array by its unique ID.
     * @param {string} fileIdToRemove - The unique ID (timestamp + name) of the file to remove.
     */
    function removeFile(fileIdToRemove) {
        activeFiles = activeFiles.filter(file => file.uniqueId !== fileIdToRemove);
        updateUIAndProcess();
    }
    
    /**
     * A central function to refresh the UI and re-run the audit.
     * This should be called any time the activeFiles array changes.
     */
    function updateUIAndProcess() {
        displayFileList();
        updateFileCounter();
        updateSectionVisibility();
        if (activeFiles.length > 0) {
            processFilesForAudit();
        } else {
            // If no files are left, clear the audit results
            auditResults.innerHTML = '';
        }
    }

    /**
     * Updates the file counter display to show how many files are currently selected.
     */
    function updateFileCounter() {
        const count = activeFiles.length;
        if (count === 0) {
            fileCounter.textContent = 'No files selected';
        } else if (count === 1) {
            fileCounter.textContent = `${count} file selected: ${activeFiles[0].name}`;
        } else {
            fileCounter.textContent = `${count} files selected`;
        }
    }

    /**
     * Shows or hides sections based on whether files are uploaded.
     */
    function updateSectionVisibility() {
        if (activeFiles.length > 0) {
            emptyState.style.display = 'none';
            filesSection.style.display = 'block';
            auditSection.style.display = 'block';
        } else {
            emptyState.style.display = 'block';
            filesSection.style.display = 'none';
            auditSection.style.display = 'none';
        }
    }

    /**
     * Renders the list of active files to the page with delete buttons.
     */
    function displayFileList() {
        fileListUI.innerHTML = ''; // Clear the current list
        activeFiles.forEach((file, index) => {
            // Create a more robust unique ID for each file when it's first added
            if (!file.uniqueId) {
                file.uniqueId = `${Date.now()}-${file.name}`;
            }

            const li = document.createElement('li');
            li.className = 'list-group-item d-flex justify-content-between align-items-center';
            li.textContent = `${file.name} (${(file.size / 1024).toFixed(1)} KB)`;
            
            const deleteButton = document.createElement('button');
            deleteButton.className = 'btn btn-danger btn-sm delete-btn';
            deleteButton.textContent = 'Remove';
            // Store the unique ID on the button itself
            deleteButton.dataset.fileId = file.uniqueId;

            li.appendChild(deleteButton);
            fileListUI.appendChild(li);
        });
    }

    /**
     * Sends the current list of active files to the Django backend for processing.
     */
    async function processFilesForAudit() {
        noLoadingSpinner.style.display = 'none';
        loadingSpinner.style.display = 'block'; // TODO: whenever it loads it pushes everything down, fix this
        auditResults.innerHTML = '';

        const formData = new FormData();
        activeFiles.forEach(file => {
            formData.append('pdfs', file);
        });

        try {
            const response = await fetch('/intraAudit/api/process-audit/', {
                method: 'POST',
                headers: { 'X-CSRFToken': csrfToken },
                body: formData,
            });

            if (!response.ok) {
                throw new Error(`Server error: ${response.statusText}`);
            }

            const data = await response.json();
            currentAuditData = data.audit;  // Store the audit data
            displayAudit(data.audit);

        } catch (error) {
            console.error('Error processing files:', error);
            auditResults.innerHTML = '<p class="text-danger">Could not process audit.</p>';
            currentAuditData = null;
        } finally {
            loadingSpinner.style.display = 'none';
            noLoadingSpinner.style.display = 'block';
        }
    }

    function displayAudit(auditData) {
        const unreciprocatedHtml = createMissingTable('Missing Transfers ❓', auditData.unreciprocated);
        const mismatchedHtml = createMismatchTable('Mismatched Transfers ⚠️', auditData.mismatched);
        const matchedHtml = createMatchedTable('Matched Transfers ✅', auditData.matched);
        auditResults.innerHTML = unreciprocatedHtml + mismatchedHtml + matchedHtml;
    }

    function createMissingTable(title, dataArray) {
        let tableHtml = `<h3>${title}</h3>`;
        if (!dataArray || dataArray.length === 0) {
            return tableHtml + '<p>None found.</p>';
        }
        tableHtml += `
            <table class="table table-striped table-hover">
                <thead>
                    <tr>
                        <th>Reporting Store</th>
                        <th>Target Store</th>
                        <th>Direction</th>
                        <th>Amount</th>
                        <th>Date</th>
                    </tr>
                </thead>
                <tbody>
                    ${dataArray.map(row => `
                        <tr>
                            <td>${row[0]}</td>
                            <td>${row[1]}</td>
                            <td>${row[2]}</td>
                            <td>$${row[3].toFixed(2)}</td>
                            <td>${row[4]}</td>
                        </tr>
                    `).join('')}
                </tbody>
            </table>
        `;
        return tableHtml;
    }

    function createMismatchTable(title, dataArray) {
        let tableHtml = `<h3>${title}</h3>`;
        if (!dataArray || dataArray.length === 0) {
            return tableHtml + '<p>None found.</p>';
        }
        tableHtml += `
            <table class="table table-striped table-hover">
                <thead>
                    <tr>
                        <th>Store A</th>
                        <th>Store A Amount</th>
                        <th>Store A Date</th>
                        <th>Store A Direction</th>
                        <th>Store B</th>
                        <th>Store B Amount</th>
                        <th>Store B Date</th>
                    </tr>
                </thead>
                <tbody>
                    ${dataArray.map(row => `
                        <tr>
                            <td>${row[0]}</td>
                            <td>$${row[1].toFixed(2)}</td>
                            <td>${row[2]}</td>
                            <td>${row[6]}</td>
                            <td>${row[3]}</td>
                            <td>$${row[4].toFixed(2)}</td>
                            <td>${row[5]}</td>
                        </tr>
                    `).join('')}
                </tbody>
            </table>
        `;
        return tableHtml;
    }

    function createMatchedTable(title, dataArray) {
        let tableHtml = `<h3>${title}</h3>`;
        if (!dataArray || dataArray.length === 0) {
            return tableHtml + '<p>None found.</p>';
        }
        tableHtml += `
            <table class="table table-striped table-hover">
                <thead>
                    <tr>
                        <th>Store A</th>
                        <th>Store A Amount</th>
                        <th>Store A Date</th>
                        <th>Store A Direction</th>
                        <th>Store B</th>
                        <th>Store B Amount</th>
                        <th>Store B Date</th>
                    </tr>
                </thead>
                <tbody>
                    ${dataArray.map(row => `
                        <tr>
                            <td>${row[0]}</td>
                            <td>$${row[1].toFixed(2)}</td>
                            <td>${row[2]}</td>
                            <td>${row[6]}</td>
                            <td>${row[3]}</td>
                            <td>$${row[4].toFixed(2)}</td>
                            <td>${row[5]}</td>
                        </tr>
                    `).join('')}
                </tbody>
            </table>
        `;
        return tableHtml;
    }

    // --- SAVE/DOWNLOAD FUNCTIONS ---

    /**
     * Saves the current audit to the user's account
     */
    async function saveAuditToAccount(auditName) {
        try {
            const response = await fetch('/intraAudit/api/save-audit/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrfToken
                },
                body: JSON.stringify({
                    name: auditName,
                    audit_data: currentAuditData
                })
            });

            if (!response.ok) {
                throw new Error(`Server error: ${response.statusText}`);
            }

            const data = await response.json();
            alert(`Audit "${auditName}" saved successfully!`);
        } catch (error) {
            console.error('Error saving audit:', error);
            alert('Failed to save audit. Please try again.');
        }
    }

    /**
     * Downloads the current audit as a CSV file
     */
    function downloadAuditAsCSV() {
        const csvContent = convertAuditToCSV(currentAuditData);
        const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
        const link = document.createElement('a');
        const url = URL.createObjectURL(blob);

        link.setAttribute('href', url);
        link.setAttribute('download', `audit_${new Date().toISOString().split('T')[0]}.csv`);
        link.style.visibility = 'hidden';
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
    }

    /**
     * Converts audit data to CSV format
     */
    function convertAuditToCSV(auditData) {
        let csv = '';

        // Missing Transfers
        csv += 'Missing Transfers\n';
        csv += 'Reporting Store,Target Store,Direction,Amount,Date\n';
        if (auditData.unreciprocated && auditData.unreciprocated.length > 0) {
            auditData.unreciprocated.forEach(row => {
                csv += `${row[0]},${row[1]},${row[2]},${row[3]},${row[4]}\n`;
            });
        }
        csv += '\n';

        // Mismatched Transfers
        csv += 'Mismatched Transfers\n';
        csv += 'Store A,Store A Amount,Store A Date,Store A Direction,Store B,Store B Amount,Store B Date\n';
        if (auditData.mismatched && auditData.mismatched.length > 0) {
            auditData.mismatched.forEach(row => {
                csv += `${row[0]},${row[1]},${row[2]},${row[6]},${row[3]},${row[4]},${row[5]}\n`;
            });
        }
        csv += '\n';

        // Matched Transfers
        csv += 'Matched Transfers\n';
        csv += 'Store A,Store A Amount,Store A Date,Store A Direction,Store B,Store B Amount,Store B Date\n';
        if (auditData.matched && auditData.matched.length > 0) {
            auditData.matched.forEach(row => {
                csv += `${row[0]},${row[1]},${row[2]},${row[6]},${row[3]},${row[4]},${row[5]}\n`;
            });
        }

        return csv;
    }

    /**
     * Downloads the current audit as a PDF file
     */
    async function downloadAuditAsPDF() {
        try {
            const response = await fetch('/intraAudit/api/download-audit-pdf/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrfToken
                },
                body: JSON.stringify({
                    audit_data: currentAuditData
                })
            });

            if (!response.ok) {
                throw new Error(`Server error: ${response.statusText}`);
            }

            const blob = await response.blob();
            const url = window.URL.createObjectURL(blob);
            const link = document.createElement('a');
            link.href = url;
            link.setAttribute('download', `audit_${new Date().toISOString().split('T')[0]}.pdf`);
            document.body.appendChild(link);
            link.click();
            link.remove();
        } catch (error) {
            console.error('Error downloading PDF:', error);
            alert('Failed to download PDF. Please try again.');
        }
    }
});