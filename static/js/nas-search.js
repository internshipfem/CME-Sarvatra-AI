// A bounded, read-only lexical search of a folder selected in this browser tab.
const nasSearch = (() => {
    const status = document.getElementById('nasStatus');
    const disconnect = document.getElementById('nasDisconnect');
    const ignored = new Set('the a an to of in on for and or is are was were be by from with which what who when does do did how please tell me about'.split(' '));
    const maxFileBytes = 1024 * 1024;
    const maxScanBytes = 16 * maxFileBytes;
    let folder = null;

    async function readSections(file, signal) {
        if (!/\.(pdf|docx)$/i.test(file.name)) return [{location: '', text: await file.text()}];
        const body = new FormData();
        body.append('file', file);
        const response = await fetch('/api/search/extract/', {
            method: 'POST', body, signal, headers: {'X-CSRFToken': getCsrfToken()}
        });
        if (!response.ok) return [];
        return (await response.json()).sections;
    }

    document.getElementById('nasChoose').onclick = async () => {
        if (!window.showDirectoryPicker) {
            status.textContent = 'Folder access requires a supported browser such as Edge on localhost or HTTPS.';
            return;
        }
        try {
            folder = await window.showDirectoryPicker({ mode: 'read' });
            status.textContent = folder.name + ' · PDF and Word files are sent to Sarvatra for text extraction.';
            disconnect.hidden = false;
        } catch (error) {
            if (error.name === 'AbortError') {
                if (!folder) status.textContent = 'No folder selected.';
            } else {
                status.textContent = 'Folder access was unavailable.';
            }
        }
    };
    disconnect.onclick = () => {
        folder = null;
        disconnect.hidden = true;
        status.textContent = '';
    };

    async function find(question, signal) {
        const root = folder;
        const terms = new Set((question.toLowerCase().match(/[\p{L}\p{N}]+/gu) || []).filter(word => !ignored.has(word)));
        const hits = [];
        let entries = 0, bytes = 0, skipped = 0;
        for await (const handle of root.values()) {
            signal.throwIfAborted();
            if (++entries > 256) { skipped++; break; }
            if (handle.kind !== 'file' || !/\.(txt|md|markdown|csv|tsv|pdf|docx)$/i.test(handle.name)) continue;
            try {
                const file = await handle.getFile();
                if (file.size > 4 * maxFileBytes || bytes + file.size > maxScanBytes) { skipped++; continue; }
                bytes += file.size;
                const sections = await readSections(file, signal);
                if (!sections.length) skipped++;
                let best = null;
                for (const section of sections) {
                    const lines = section.text.split(/\r?\n/);
                    for (let i = 0; i < lines.length; i++) {
                        // Bound long lines as well as multiline passages.
                        for (let offset = 0; offset < lines[i].length; offset += 900) {
                            const line = lines[i].slice(offset, offset + 900);
                            const words = new Set(line.toLowerCase().match(/[\p{L}\p{N}]+/gu) || []);
                            let score = 0;
                            for (const term of terms) if (words.has(term)) score++;
                            if (score && (!best || score > best.score)) {
                                const next = lines[i + 1] || '';
                                const excerpt = offset + 900 >= lines[i].length && next ? (line + '\n' + next).slice(0, 1200) : line;
                                best = {score, name: handle.name, line: i + 1, location: section.location, excerpt, root,
                                    modified: file.lastModified, size: file.size};
                            }
                        }
                    }
                }
                if (best) {
                    hits.push(best);
                    hits.sort((a,b) => b.score - a.score || a.name.localeCompare(b.name));
                    hits.splice(3);
                }
            } catch (error) {
                if (!['NotAllowedError', 'NotReadableError', 'NotFoundError'].includes(error.name)) throw error;
                skipped++;
            }
        }
        signal.throwIfAborted();
        if (root !== folder) throw new Error('The search folder changed. Send your question again.');
        status.textContent = root.name + (skipped ? ' · partial search (access or scan limits).' : ' · search complete.');
        return hits;
    }

    function showSources(parent, hits) {
        hits.forEach((hit, i) => {
            const button = document.createElement('button');
            button.type = 'button';
            button.textContent = '[' + (i + 1) + '] ' + hit.name + ', ' +
                (hit.location ? hit.location + ', ' : '') + 'line ' + hit.line;
            const passage = document.createElement('blockquote');
            passage.textContent = hit.excerpt;
            button.onclick = async () => {
                try {
                    const handle = await hit.root.getFileHandle(hit.name);
                    const file = await handle.getFile();
                    if (file.size !== hit.size || file.lastModified !== hit.modified) {
                        status.textContent = 'The source changed. Search again to see the current passage.';
                        return;
                    }
                    const section = (await readSections(file)).find(item => item.location === hit.location);
                    if (!section) throw new Error();
                    const lines = section.text.split(/\r?\n/);
                    const view = document.getElementById('nasSourceText');
                    view.replaceChildren();
                    const start = Math.min(hit.line - 1, lines.length);
                    const mark = document.createElement('mark');
                    mark.textContent = lines[start] || '';
                    view.append(lines.slice(0, start).join('\n') + '\n', mark, '\n' + lines.slice(start + 1).join('\n'));
                    document.getElementById('nasSourceTitle').textContent = hit.name + ' · current file';
                    document.getElementById('nasSource').showModal();
                    mark.scrollIntoView({block:'center'});
                } catch {
                    status.textContent = 'The source could not be opened. Check folder access or select the folder again.';
                }
            };
            parent.append(button, passage);
        });
    }
    function showHostedSources(parent, hits) {
        hits.forEach((hit, index) => {
            const link = document.createElement('a');
            link.href = hit.url;
            link.textContent = `[${index + 1}] ${hit.name}, ${hit.location ? hit.location + ', ' : ''}line ${hit.line}`;
            link.title = hit.nas_path;
            const passage = document.createElement('blockquote');
            passage.textContent = hit.excerpt;
            parent.append(link, passage);
        });
    }

    return { get connected() { return Boolean(folder); }, find, showSources, showHostedSources };
})();
