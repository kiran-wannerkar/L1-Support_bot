class ChatBot {
    constructor() {
        this.chatMessages = document.getElementById('chatMessages');
        this.messageInput = document.getElementById('messageInput');
        this.sendButton = document.getElementById('sendButton');
        this.sessionList = document.getElementById('sessionList');
        this.newChatBtn = document.getElementById('newChatBtn');
        this.sidebarToggle = document.getElementById('sidebarToggle');
        this.sidebar = document.querySelector('.sidebar');
        this.toolSelector = document.getElementById('toolSelector');
        this.toolDropdown = document.getElementById('toolDropdown');
        this.projectPopup = document.getElementById('projectPopup');
        
        this.sessions = JSON.parse(localStorage.getItem('chatSessions')) || [];
        this.currentSessionId = localStorage.getItem('currentSessionId') || null;
        this.sessionMemory = [];
        this.selectedTool = localStorage.getItem('selectedTool') || 'tibco';
        this.selectedProject = localStorage.getItem('selectedProject') || 'jsw';
        this.isDarkTheme = localStorage.getItem('darkTheme') === 'true';
        this.queryHistory = JSON.parse(localStorage.getItem('queryHistory')) || [];
        this.currentRequest = null;
        this.isProcessing = false;
        
        this.initializeEventListeners();
        this.initializeToolSelector();
        this.initializeTheme();
        this.initializeSessions();
        this.setInitialTime();
        this.createNotificationContainer();
        this.createQueryHistoryDropdown();
    }

    initializeEventListeners() {
        this.sendButton.addEventListener('click', () => {
            if (this.isProcessing) {
                this.stopCurrentProcess();
            } else {
                this.sendMessage();
            }
        });
        
        // Generate session ID for conversation tracking
        this.sessionId = 'session_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
        this.messageInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') {
                this.sendMessage();
            }
        });
        this.newChatBtn.addEventListener('click', () => this.createNewSession());
        
        // Upload button functionality
        const uploadButton = document.getElementById('uploadButton');
        const fileInput = document.getElementById('fileInput');
        const webSearchButton = document.getElementById('webSearchButton');
        
        uploadButton.addEventListener('click', () => {
            fileInput.click();
        });
        
        fileInput.addEventListener('change', (e) => {
            this.handleFileUpload(e);
        });
        
        // Web search button functionality
        webSearchButton.addEventListener('click', () => {
            this.performWebSearch();
        });
        
        // Add clear all conversations button (right-click on new chat)
        this.newChatBtn.addEventListener('contextmenu', (e) => {
            e.preventDefault();
            this.showClearAllDialog();
        });
        this.sidebarToggle.addEventListener('click', () => this.toggleSidebar());
        
        // Query history and editing functionality
        this.messageInput.addEventListener('keydown', (e) => {
            if (e.key === 'ArrowUp' && this.messageInput.value === '') {
                this.showQueryHistory();
            }
            if (e.key === 'Escape') {
                this.hideQueryHistory();
                if (this.isProcessing) {
                    this.stopCurrentProcess();
                }
            }
        });
        
        // Stop button functionality
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape' && this.isProcessing) {
                this.stopCurrentProcess();
            }
        });
        
        // Tool dropdown event listeners
        this.toolSelector.addEventListener('click', (e) => {
            e.stopPropagation();
            this.toggleToolDropdown();
        });
        
        document.querySelectorAll('.tool-dropdown-item').forEach(item => {
            item.addEventListener('click', (e) => {
                const tool = e.currentTarget.getAttribute('data-tool');
                if (tool === 'tibco') {
                    this.showProjectPopup();
                } else {
                    this.selectTool(tool);
                    this.hideToolDropdown();
                }
            });
        });
        
        // Project popup event listeners
        document.getElementById('closePopup').addEventListener('click', (e) => {
            e.stopPropagation();
            this.hideProjectPopup();
        });
        
        document.querySelectorAll('.project-item').forEach(item => {
            item.addEventListener('click', (e) => {
                e.stopPropagation();
                const project = e.currentTarget.getAttribute('data-project');
                this.selectProject(project);
                this.selectTool('tibco');
                this.hideProjectPopup();
                this.hideToolDropdown();
            });
        });
        
        // Theme toggle event listener
        const themeToggle = document.getElementById('themeToggle');
        themeToggle.addEventListener('click', () => this.toggleTheme());
        
        // Close dropdown when clicking outside
        document.addEventListener('click', (e) => {
            if (!e.target.closest('.tool-dropdown') && !e.target.closest('.project-popup')) {
                this.hideToolDropdown();
                this.hideProjectPopup();
            }
        });
        
        // Initialize LLM Config after DOM is ready
        setTimeout(() => this.initializeLLMConfig(), 100);
    }

    initializeToolSelector() {
        this.updateToolSelector();
        this.updateToolDropdown();
    }
    
    initializeTheme() {
        this.applyTheme();
        this.updateThemeIcon();
    }
    
    toggleTheme() {
        this.isDarkTheme = !this.isDarkTheme;
        localStorage.setItem('darkTheme', this.isDarkTheme);
        this.applyTheme();
        this.updateThemeIcon();
        this.showNotification(`${this.isDarkTheme ? 'Dark' : 'Light'} theme activated`, 'success');
    }
    
    applyTheme() {
        if (this.isDarkTheme) {
            document.body.classList.add('dark-theme');
        } else {
            document.body.classList.remove('dark-theme');
        }
    }
    
    updateThemeIcon() {
        const themeToggle = document.getElementById('themeToggle');
        const icon = themeToggle.querySelector('i');
        
        if (this.isDarkTheme) {
            icon.className = 'fas fa-moon';
            themeToggle.title = 'Switch to light theme';
        } else {
            icon.className = 'fas fa-sun';
            themeToggle.title = 'Switch to dark theme';
        }
    }
    
    toggleToolDropdown() {
        this.toolDropdown.classList.toggle('show');
    }
    
    hideToolDropdown() {
        this.toolDropdown.classList.remove('show');
    }
    
    updateToolSelector() {
        let toolIcon, toolName;
        
        if (this.selectedTool === 'tibco') {
            toolIcon = 'fas fa-cogs';
            toolName = `TIBCO (${this.selectedProject.toUpperCase()})`;
        } else if (this.selectedTool === 'workato') {
            toolIcon = 'fas fa-link';
            toolName = 'WORKATO';
        } else if (this.selectedTool === 'spotfire') {
            toolIcon = 'fas fa-chart-bar';
            toolName = 'TIBCO SPOTFIRE';
        }
        
        this.toolSelector.innerHTML = `
            <i class="${toolIcon}"></i>
            <span>${toolName}</span>
            <i class="fas fa-chevron-down"></i>
        `;
    }
    
    updateToolDropdown() {
        document.querySelectorAll('.tool-dropdown-item').forEach(item => {
            item.classList.remove('active');
            if (item.getAttribute('data-tool') === this.selectedTool) {
                item.classList.add('active');
            }
        });
    }
    
    showProjectPopup() {
        this.projectPopup.classList.add('show');
        this.updateProjectSelection();
        this.updateProjectHeader();
    }
    
    hideProjectPopup() {
        this.projectPopup.classList.remove('show');
    }
    
    selectProject(project) {
        this.selectedProject = project;
        localStorage.setItem('selectedProject', project);
        this.updateProjectSelection();
        this.updateProjectHeader();
        this.updateToolSelector();
    }
    
    updateProjectSelection() {
        document.querySelectorAll('.project-item').forEach(item => {
            item.classList.remove('selected');
            if (item.getAttribute('data-project') === this.selectedProject) {
                item.classList.add('selected');
            }
        });
    }
    
    updateProjectHeader() {
        const projectHeader = document.getElementById('selectedProjectName');
        if (projectHeader) {
            projectHeader.textContent = this.selectedProject.toUpperCase();
        }
    }
    
    selectTool(tool) {
        this.selectedTool = tool;
        localStorage.setItem('selectedTool', tool);
        
        // Update UI
        this.updateToolSelector();
        this.updateToolDropdown();
        
        // Show notification with project info for TIBCO
        let toolName = tool.charAt(0).toUpperCase() + tool.slice(1);
        if (tool === 'tibco') {
            const projectName = this.selectedProject.toUpperCase();
            toolName = `${toolName} (${projectName})`;
        }
        this.showNotification(`${toolName} agent selected`, 'success');
        
        // Create new session when tool changes
        this.createNewSession();
    }

    initializeSessions() {
        // Always start with a new chat session
        this.createNewSession();
        if (this.sessions.length > 1) {
            this.renderSessionList();
        }
    }

    createNewSession() {
        const sessionId = 'session_' + Date.now();
        const newSession = {
            id: sessionId,
            title: 'New Chat',
            messages: [],
            createdAt: new Date().toISOString(),
            lastMessage: 'Hello, welcome to L1 support bot! How can I help you today?'
        };
        
        this.sessions.unshift(newSession);
        this.currentSessionId = sessionId;
        this.sessionMemory = [];
        
        this.saveSessionsToStorage();
        this.renderSessionList();
        this.clearChatMessages();
        this.addInitialMessage();
        
        // Show notification for new chat
        if (this.sessions.length > 1) {
            this.showNotification('New conversation started', 'success');
        }
    }

    loadSession(sessionId) {
        const session = this.sessions.find(s => s.id === sessionId);
        if (!session) return;
        
        this.currentSessionId = sessionId;
        localStorage.setItem('currentSessionId', sessionId);
        
        this.sessionMemory = session.messages || [];
        this.clearChatMessages();
        
        if (session.messages.length === 0) {
            this.addInitialMessage();
        } else {
            session.messages.forEach(msg => {
                this.addMessage(msg.content, msg.isUser, false);
            });
        }
        
        this.updateActiveSession();
    }

    updateActiveSession() {
        document.querySelectorAll('.session-item').forEach(item => {
            item.classList.remove('active');
        });
        const activeItem = document.querySelector(`[data-session-id="${this.currentSessionId}"]`);
        if (activeItem) {
            activeItem.classList.add('active');
        }
    }

    renderSessionList() {
        this.sessionList.innerHTML = '';
        
        this.sessions.forEach(session => {
            const sessionItem = document.createElement('div');
            sessionItem.className = 'session-item';
            sessionItem.setAttribute('data-session-id', session.id);
            
            const timeAgo = this.getTimeAgo(new Date(session.createdAt));
            
            sessionItem.innerHTML = `
                <button class="delete-btn" data-session-id="${session.id}" title="Delete conversation">
                    <i class="fas fa-times"></i>
                </button>
                <div class="session-title">${session.title}</div>
                <div class="session-preview">${session.lastMessage}</div>
                <div class="session-time">${timeAgo}</div>
            `;
            
            sessionItem.addEventListener('click', (e) => {
                if (e.target.closest('.delete-btn')) {
                    e.stopPropagation();
                    // Prevent accidental deletion by requiring double-click on delete button
                    const deleteBtn = e.target.closest('.delete-btn');
                    if (deleteBtn.classList.contains('confirm-delete')) {
                        this.deleteSession(session.id);
                        deleteBtn.classList.remove('confirm-delete');
                    } else {
                        deleteBtn.classList.add('confirm-delete');
                        deleteBtn.innerHTML = '<i class="fas fa-exclamation"></i>';
                        deleteBtn.title = 'Click again to confirm deletion';
                        
                        // Reset after 3 seconds
                        setTimeout(() => {
                            deleteBtn.classList.remove('confirm-delete');
                            deleteBtn.innerHTML = '<i class="fas fa-times"></i>';
                            deleteBtn.title = 'Delete conversation';
                        }, 3000);
                    }
                    return;
                }
                this.loadSession(session.id);
            });
            
            this.sessionList.appendChild(sessionItem);
        });
        
        this.updateActiveSession();
    }

    getTimeAgo(date) {
        const now = new Date();
        const diffMs = now - date;
        const diffMins = Math.floor(diffMs / 60000);
        const diffHours = Math.floor(diffMs / 3600000);
        const diffDays = Math.floor(diffMs / 86400000);
        
        if (diffMins < 1) return 'Just now';
        if (diffMins < 60) return `${diffMins}m ago`;
        if (diffHours < 24) return `${diffHours}h ago`;
        return `${diffDays}d ago`;
    }

    toggleSidebar() {
        this.sidebar.classList.toggle('hidden');
    }

    clearChatMessages() {
        this.chatMessages.innerHTML = '';
    }

    addInitialMessage() {
        this.addMessage('Hello, welcome to L1 support bot! How can I help you today?', false, false);
    }

    deleteSession(sessionId) {
        if (this.sessions.length <= 1) {
            alert('Cannot delete the last conversation. At least one conversation must remain.');
            return;
        }
        
        const session = this.sessions.find(s => s.id === sessionId);
        const sessionTitle = session ? session.title : 'this conversation';
        
        // Enhanced confirmation dialog
        const confirmDelete = confirm(
            `⚠️ Delete Conversation\n\n` +
            `Are you sure you want to permanently delete "${sessionTitle}"?\n\n` +
            `This action cannot be undone and all messages in this conversation will be lost.`
        );
        
        if (confirmDelete) {
            this.sessions = this.sessions.filter(s => s.id !== sessionId);
            
            if (this.currentSessionId === sessionId) {
                this.currentSessionId = this.sessions[0].id;
                this.loadSession(this.currentSessionId);
            }
            
            this.saveSessionsToStorage();
            this.renderSessionList();
            
            // Show success message
            this.showNotification('Conversation deleted successfully', 'success');
        }
    }
    
    showClearAllDialog() {
        const confirmClear = confirm(
            `⚠️ Clear All Conversations\n\n` +
            `Are you sure you want to delete ALL conversation history?\n\n` +
            `This will permanently delete all ${this.sessions.length} conversations and cannot be undone.`
        );
        
        if (confirmClear) {
            const secondConfirm = confirm(
                `⚠️ FINAL CONFIRMATION\n\n` +
                `This is your last chance to cancel.\n\n` +
                `Click OK to permanently delete ALL conversations.`
            );
            
            if (secondConfirm) {
                this.clearAllSessions();
            }
        }
    }
    
    clearAllSessions() {
        // Clear all sessions and start fresh
        this.sessions = [];
        localStorage.removeItem('chatSessions');
        localStorage.removeItem('currentSessionId');
        
        // Create a new session
        this.createNewSession();
        
        this.showNotification('All conversations cleared successfully', 'success');
    }

    saveSessionsToStorage() {
        // Limit to 50 sessions to prevent localStorage from growing too large
        if (this.sessions.length > 50) {
            this.sessions = this.sessions.slice(0, 50);
        }
        
        localStorage.setItem('chatSessions', JSON.stringify(this.sessions));
        localStorage.setItem('currentSessionId', this.currentSessionId);
    }

    updateCurrentSession(userMessage, botResponse) {
        const session = this.sessions.find(s => s.id === this.currentSessionId);
        if (!session) return;
        
        session.messages.push(
            { content: userMessage, isUser: true, timestamp: new Date().toISOString() },
            { content: botResponse, isUser: false, timestamp: new Date().toISOString() }
        );
        
        // Update session title based on first user message
        if (session.title === 'New Chat' && userMessage.length > 0) {
            session.title = userMessage.length > 30 ? userMessage.substring(0, 30) + '...' : userMessage;
        }
        
        session.lastMessage = botResponse.length > 50 ? botResponse.substring(0, 50) + '...' : botResponse;
        
        this.saveSessionsToStorage();
        this.renderSessionList();
    }

    setInitialTime() {
        const initialTimeEl = document.getElementById('initialTime');
        if (initialTimeEl) {
            initialTimeEl.textContent = this.getCurrentTime();
        }
    }

    getCurrentTime() {
        return new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    }

    addMessage(content, isUser = false, saveToSession = true) {
        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${isUser ? 'user-message' : 'bot-message'}`;
        
        const avatarIcon = isUser ? 'fas fa-user' : 'fas fa-robot';
        const editIcon = isUser ? '<button class="edit-query-btn" title="Edit query"><svg width="20" height="20" viewBox="0 0 20 20" fill="currentColor" xmlns="http://www.w3.org/2000/svg" class="icon"><path d="M11.3312 3.56837C12.7488 2.28756 14.9376 2.33009 16.3038 3.6963L16.4318 3.83106C17.6712 5.20294 17.6712 7.29708 16.4318 8.66895L16.3038 8.80372L10.0118 15.0947C9.68833 15.4182 9.45378 15.6553 9.22179 15.8457L8.98742 16.0225C8.78227 16.1626 8.56423 16.2832 8.33703 16.3828L8.10753 16.4756C7.92576 16.5422 7.73836 16.5902 7.5216 16.6348L6.75695 16.7705L4.36339 17.169C4.22053 17.1928 4.06908 17.2188 3.94054 17.2285C3.84177 17.236 3.70827 17.2386 3.56261 17.2031L3.41417 17.1543C3.19115 17.0586 3.00741 16.8908 2.89171 16.6797L2.84581 16.5859C2.75951 16.3846 2.76168 16.1912 2.7716 16.0596C2.7813 15.931 2.80736 15.7796 2.83117 15.6367L3.2296 13.2432L3.36437 12.4785C3.40893 12.2616 3.45789 12.0745 3.52453 11.8926L3.6173 11.6621C3.71685 11.4352 3.83766 11.2176 3.97765 11.0127L4.15343 10.7783C4.34386 10.5462 4.58164 10.312 4.90538 9.98829L11.1964 3.6963L11.3312 3.56837ZM5.84581 10.9287C5.49664 11.2779 5.31252 11.4634 5.18663 11.6162L5.07531 11.7627C4.98188 11.8995 4.90151 12.0448 4.83507 12.1963L4.77355 12.3506C4.73321 12.4607 4.70242 12.5761 4.66808 12.7451L4.54113 13.4619L4.14269 15.8555L4.14171 15.8574H4.14464L6.5382 15.458L7.25499 15.332C7.424 15.2977 7.5394 15.2669 7.64953 15.2266L7.80285 15.165C7.95455 15.0986 8.09947 15.0174 8.23644 14.9238L8.3839 14.8135C8.53668 14.6876 8.72225 14.5035 9.0714 14.1543L14.0587 9.16602L10.8331 5.94044L5.84581 10.9287ZM15.3634 4.63673C14.5281 3.80141 13.2057 3.74938 12.3097 4.48048L12.1368 4.63673L11.7735 5.00001L15.0001 8.22559L15.3634 7.86329L15.5196 7.68946C16.2015 6.85326 16.2015 5.64676 15.5196 4.81056L15.3634 4.63673Z"></path></svg></button>' : '';
        
        messageDiv.innerHTML = `
            <div class="message-avatar">
                <i class="${avatarIcon}"></i>
            </div>
            <div class="message-bubble">
                <div class="message-content">${this.makeDocumentsClickable(content)}</div>
                <div class="message-time">${this.getCurrentTime()}</div>
                ${editIcon}
            </div>
        `;
        
        this.chatMessages.appendChild(messageDiv);
        this.addDocumentClickListeners(messageDiv);
        
        // Add edit functionality for user messages
        if (isUser) {
            const editBtn = messageDiv.querySelector('.edit-query-btn');
            if (editBtn) {
                editBtn.addEventListener('click', () => this.editQuery(content));
            }
        }
        
        this.scrollToBottom();
        
        if (saveToSession) {
            this.sessionMemory.push({ role: isUser ? 'user' : 'bot', content: content });
        }
    }

    makeDocumentsClickable(content) {
        return content
            .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
            .replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" class="web-link" target="_blank" rel="noopener noreferrer">$1</a>')
            .replace(/🔗\s*(https:\/\/[^\s]+)/g, '🔗 <a href="$1" class="drive-link" target="_blank" rel="noopener noreferrer">$1</a>')
            .replace(/•\s*([\w\s]+\.(pdf|doc|docx|txt|xlsx|ppt|pptx))(?!.*\|)/gi, 
                '• <span class="document-link" data-doc="$1">$1</span>')
            .replace(/\n/g, '<br>');
    }

    addDocumentClickListeners(messageDiv) {
        const docLinks = messageDiv.querySelectorAll('.document-link[data-doc]');
        docLinks.forEach(link => {
            link.addEventListener('click', () => {
                const docName = link.getAttribute('data-doc');
                this.openDocument(docName);
            });
        });
        
        const embedLinks = messageDiv.querySelectorAll('a[href*="/embed/"], a[href*="/show/"]');
        embedLinks.forEach(link => {
            link.addEventListener('click', (e) => {
                e.preventDefault();
                const url = link.getAttribute('href');
                this.embedDocument(url);
            });
        });
    }

    openDocument(docName) {
        window.open(`/view/${docName}`, '_blank');
    }
    
    async embedDocument(url) {
        try {
            // Check if it's a /show/ URL for document display
            if (url.includes('/show/')) {
                const response = await fetch(url);
                const data = await response.json();
                
                if (data.content_parts) {
                    this.displayDocumentContent(data);
                } else {
                    this.addMessage('Could not load document content.');
                }
                return;
            }
            
            // Original embed functionality
            const response = await fetch(url);
            const data = await response.json();
            
            if (data.embed) {
                const embedHtml = `
                    <div style="border: 1px solid #e5e7eb; border-radius: 8px; overflow: hidden; margin: 10px 0;">
                        <div style="background: #f3f4f6; padding: 10px; font-weight: bold;">
                            📄 ${data.filename}
                        </div>
                        <iframe src="${data.embed}" width="100%" height="600px" frameborder="0" style="display: block;"></iframe>
                    </div>
                `;
                this.addMessage(embedHtml);
            } else {
                this.addMessage('Could not load document.');
            }
        } catch (error) {
            this.addMessage('Error loading document.');
        }
    }
    
    displayDocumentContent(data) {
        let documentHtml = `
            <div style="border: 1px solid #e5e7eb; border-radius: 8px; overflow: hidden; margin: 10px 0; max-height: 600px; overflow-y: auto;">
                <div style="background: #f3f4f6; padding: 10px; font-weight: bold; position: sticky; top: 0; z-index: 1;">
                    📄 ${data.filename}
                </div>
                <div style="padding: 15px; line-height: 1.6;">
        `;
        
        data.content_parts.forEach(part => {
            switch(part.type) {
                case 'text':
                    documentHtml += `<p style="margin: 10px 0; white-space: pre-wrap;">${part.content}</p>`;
                    break;
                case 'image':
                    documentHtml += `<img src="${part.data}" style="max-width: 100%; margin: 10px 0; border: 1px solid #ddd; border-radius: 5px; display: block;" alt="Document Image">`;
                    break;
                case 'page_header':
                    documentHtml += `<h3 style="color: #333; border-bottom: 1px solid #ccc; padding-bottom: 5px; margin: 20px 0 10px 0;">${part.content}</h3>`;
                    break;
            }
        });
        
        documentHtml += `
                </div>
            </div>
        `;
        
        this.addMessage(documentHtml);
    }


    addTypingIndicator() {
        const typingDiv = document.createElement('div');
        typingDiv.className = 'message bot-message';
        typingDiv.id = 'typing-indicator';
        
        typingDiv.innerHTML = `
            <div class="message-avatar">
                <i class="fas fa-robot"></i>
            </div>
            <div class="message-bubble">
                <div class="typing-indicator">
                    <div class="typing-dots">
                        <span></span>
                        <span></span>
                        <span></span>
                    </div>
                </div>
            </div>
        `;
        
        this.chatMessages.appendChild(typingDiv);
        this.scrollToBottom();
    }

    removeTypingIndicator() {
        const typingIndicator = document.getElementById('typing-indicator');
        if (typingIndicator) {
            typingIndicator.remove();
        }
    }

    scrollToBottom() {
        this.chatMessages.scrollTop = this.chatMessages.scrollHeight;
    }

    handleFileUpload(event) {
        const file = event.target.files[0];
        if (!file) return;
        
        // Check if it's an image
        if (!file.type.startsWith('image/')) {
            this.showNotification('Please select an image file', 'error');
            return;
        }
        
        // Check file size (max 5MB)
        if (file.size > 5 * 1024 * 1024) {
            this.showNotification('Image size should be less than 5MB', 'error');
            return;
        }
        
        const reader = new FileReader();
        reader.onload = (e) => {
            const imageData = e.target.result;
            this.addImageMessage(imageData, file.name);
            this.processImageUpload(imageData, file.name);
        };
        reader.readAsDataURL(file);
        
        // Clear the file input
        event.target.value = '';
    }
    
    addImageMessage(imageData, fileName) {
        const messageDiv = document.createElement('div');
        messageDiv.className = 'message user-message';
        
        messageDiv.innerHTML = `
            <div class="message-avatar">
                <i class="fas fa-user"></i>
            </div>
            <div class="message-bubble">
                <div class="message-content">
                    <div class="image-upload">
                        <img src="${imageData}" alt="${fileName}" style="max-width: 300px; max-height: 200px; border-radius: 8px;">
                        <p style="margin: 8px 0 0 0; font-size: 12px; color: #666;">📷 ${fileName}</p>
                    </div>
                </div>
                <div class="message-time">${this.getCurrentTime()}</div>
            </div>
        `;
        
        this.chatMessages.appendChild(messageDiv);
        this.scrollToBottom();
    }
    
    async processImageUpload(imageData, fileName) {
        // Update UI for processing
        this.setProcessingState(true);
        
        // Show typing indicator
        this.addTypingIndicator();
        
        try {
            // Send image to backend for analysis
            const response = await this.sendImageToBackend(imageData, fileName);
            
            // Remove typing indicator and add bot response
            this.removeTypingIndicator();
            this.addMessage(response);
            
            // Update session
            this.updateCurrentSession(`[Image: ${fileName}]`, response);
            
        } catch (error) {
            this.removeTypingIndicator();
            if (error.name === 'AbortError') {
                const cancelMsg = 'Image analysis was cancelled by user.';
                this.addMessage(cancelMsg);
                this.updateCurrentSession(`[Image: ${fileName}]`, cancelMsg);
            } else {
                const errorMsg = 'Sorry, I could not analyze the image. Please try again.';
                this.addMessage(errorMsg);
                this.updateCurrentSession(`[Image: ${fileName}]`, errorMsg);
                console.error('Image upload error:', error);
            }
        } finally {
            this.setProcessingState(false);
        }
    }
    
    async sendImageToBackend(imageData, fileName) {
        const requestData = {
            image: imageData,
            filename: fileName,
            tool: this.selectedTool
        };

        // Create AbortController for cancellation
        const controller = new AbortController();
        this.currentRequest = controller;

        const response = await fetch('/api/image', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(requestData),
            signal: controller.signal
        });

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        const data = await response.json();
        return data.response;
    }

    async sendMessage() {
        const message = this.messageInput.value.trim();
        if (!message) return;
        
        // Save to query history
        this.saveToQueryHistory(message);

        // Add user message
        this.addMessage(message, true);
        
        // Clear input and update UI for processing
        this.messageInput.value = '';
        this.setProcessingState(true);
        
        // Show typing indicator
        this.addTypingIndicator();

        try {
            // Send request to Python backend
            const response = await this.sendToBackend(message);
            
            // Remove typing indicator and add bot response
            this.removeTypingIndicator();
            this.addMessage(response);
            
            // Update session with both messages
            this.updateCurrentSession(message, response);
            
        } catch (error) {
            this.removeTypingIndicator();
            if (error.name === 'AbortError') {
                const cancelMsg = 'Request was cancelled by user.';
                this.addMessage(cancelMsg);
                this.updateCurrentSession(message, cancelMsg);
            } else {
                const errorMsg = 'Sorry, I encountered an error. Please try again.';
                this.addMessage(errorMsg);
                this.updateCurrentSession(message, errorMsg);
                console.error('Error:', error);
            }
        } finally {
            this.setProcessingState(false);
            this.messageInput.focus();
        }
    }

    async sendToBackend(message) {
        const requestData = {
            query: message,
            tool: this.selectedTool,
            project: this.selectedProject,
            session_id: this.sessionId
        };

        // Create AbortController for cancellation
        const controller = new AbortController();
        this.currentRequest = controller;

        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(requestData),
            signal: controller.signal
        });

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        const data = await response.json();
        return data.response;
    }
    
    async performWebSearch() {
        const query = this.messageInput.value.trim();
        if (!query) {
            this.showNotification('Please enter a search query', 'error');
            return;
        }
        
        // Save to query history
        this.saveToQueryHistory(query);

        // Add user message with search icon
        this.addMessage(`[WEB SEARCH] ${query}`, true);
        
        // Clear input and update UI for processing
        this.messageInput.value = '';
        this.setProcessingState(true);
        document.getElementById('webSearchButton').disabled = true;
        
        // Show typing indicator
        this.addTypingIndicator();

        try {
            // Send web search request
            const response = await this.sendWebSearchRequest(query);
            
            // Remove typing indicator and add search results
            this.removeTypingIndicator();
            this.addMessage(response);
            
            // Update session with both messages
            this.updateCurrentSession(`[WEB SEARCH] ${query}`, response);
            
        } catch (error) {
            this.removeTypingIndicator();
            if (error.name === 'AbortError') {
                const cancelMsg = 'Web search was cancelled by user.';
                this.addMessage(cancelMsg);
                this.updateCurrentSession(`[WEB SEARCH] ${query}`, cancelMsg);
            } else {
                const errorMsg = 'Sorry, web search is currently unavailable. Please try again later.';
                this.addMessage(errorMsg);
                this.updateCurrentSession(`[WEB SEARCH] ${query}`, errorMsg);
                console.error('Web search error:', error);
            }
        } finally {
            this.setProcessingState(false);
            document.getElementById('webSearchButton').disabled = false;
            this.messageInput.focus();
        }
    }
    
    async sendWebSearchRequest(query) {
        const requestData = {
            query: query
        };

        // Create AbortController for cancellation
        const controller = new AbortController();
        this.currentRequest = controller;

        const response = await fetch('/api/websearch', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(requestData),
            signal: controller.signal
        });

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        const data = await response.json();
        return data.response;
    }
    
    createNotificationContainer() {
        if (!document.getElementById('notification-container')) {
            const container = document.createElement('div');
            container.id = 'notification-container';
            container.style.cssText = `
                position: fixed;
                top: 20px;
                right: 20px;
                z-index: 1000;
                pointer-events: none;
            `;
            document.body.appendChild(container);
        }
    }
    
    setProcessingState(processing) {
        this.isProcessing = processing;
        this.sendButton.disabled = false; // Always keep enabled for stop functionality
        
        if (processing) {
            this.sendButton.innerHTML = '<i class="fas fa-stop"></i>';
            this.sendButton.title = 'Stop processing (ESC)';
            this.sendButton.classList.add('stop-btn');
        } else {
            this.sendButton.innerHTML = '<i class="fas fa-paper-plane"></i>';
            this.sendButton.title = 'Send message';
            this.sendButton.classList.remove('stop-btn');
            this.currentRequest = null;
        }
    }
    
    stopCurrentProcess() {
        if (this.currentRequest) {
            this.currentRequest.abort();
            this.showNotification('Process stopped by user', 'info');
        }
    }
    
    saveToQueryHistory(query) {
        // Remove if already exists
        this.queryHistory = this.queryHistory.filter(q => q !== query);
        // Add to beginning
        this.queryHistory.unshift(query);
        // Keep only last 10 queries
        this.queryHistory = this.queryHistory.slice(0, 10);
        localStorage.setItem('queryHistory', JSON.stringify(this.queryHistory));
    }
    
    createQueryHistoryDropdown() {
        const dropdown = document.createElement('div');
        dropdown.id = 'queryHistoryDropdown';
        dropdown.className = 'query-history-dropdown';
        dropdown.style.display = 'none';
        
        const inputContainer = document.querySelector('.input-container');
        inputContainer.appendChild(dropdown);
    }
    
    showQueryHistory() {
        if (this.queryHistory.length === 0) return;
        
        const dropdown = document.getElementById('queryHistoryDropdown');
        dropdown.innerHTML = '';
        
        this.queryHistory.forEach((query, index) => {
            const item = document.createElement('div');
            item.className = 'query-history-item';
            item.textContent = query.length > 50 ? query.substring(0, 50) + '...' : query;
            item.title = query;
            
            item.addEventListener('click', () => {
                this.messageInput.value = query;
                this.hideQueryHistory();
                this.messageInput.focus();
            });
            
            dropdown.appendChild(item);
        });
        
        dropdown.style.display = 'block';
        
        // Hide on click outside
        setTimeout(() => {
            document.addEventListener('click', this.hideQueryHistoryHandler.bind(this), { once: true });
        }, 100);
    }
    
    hideQueryHistory() {
        const dropdown = document.getElementById('queryHistoryDropdown');
        if (dropdown) {
            dropdown.style.display = 'none';
        }
    }
    
    hideQueryHistoryHandler(e) {
        const dropdown = document.getElementById('queryHistoryDropdown');
        if (dropdown && !dropdown.contains(e.target) && e.target !== this.messageInput) {
            this.hideQueryHistory();
        }
    }
    
    editQuery(originalQuery) {
        // Populate input with original query
        this.messageInput.value = originalQuery;
        this.messageInput.focus();
        this.messageInput.select();
        this.showNotification('Query loaded for editing', 'info');
    }
    
    initializeLLMConfig() {
        const configBtn = document.getElementById('configBtn');
        const configPanel = document.getElementById('llmConfigPanel');
        const closeConfig = document.getElementById('closeConfig');
        const saveConfig = document.getElementById('saveConfig');
        const modelSelect = document.getElementById('modelSelect');
        const apiKeyInput = document.getElementById('apiKeyInput');
        
        // Load saved config
        const savedModel = localStorage.getItem('llmModel') || 'gemini-1.5-flash';
        const savedApiKey = localStorage.getItem('llmApiKey') || '';
        modelSelect.value = savedModel;
        apiKeyInput.value = savedApiKey;
        
        configBtn.addEventListener('click', () => {
            configPanel.classList.toggle('show');
        });
        
        closeConfig.addEventListener('click', () => {
            configPanel.classList.remove('show');
        });
        
        saveConfig.addEventListener('click', () => {
            const model = modelSelect.value;
            const apiKey = apiKeyInput.value;
            
            if (!apiKey) {
                this.showNotification('Please enter API key', 'error');
                return;
            }
            
            localStorage.setItem('llmModel', model);
            localStorage.setItem('llmApiKey', apiKey);
            
            // Send to backend to update config
            this.updateBackendConfig(model, apiKey);
            
            configPanel.classList.remove('show');
            this.showNotification(`Configuration saved: ${model}`, 'success');
        });
    }
    
    async updateBackendConfig(model, apiKey) {
        try {
            await fetch('/api/config', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    model: model,
                    api_key: apiKey
                })
            });
        } catch (error) {
            console.error('Failed to update backend config:', error);
        }
    }
    
    showNotification(message, type = 'info') {
        const notification = document.createElement('div');
        notification.style.cssText = `
            background: ${type === 'success' ? '#10b981' : type === 'error' ? '#ef4444' : '#3b82f6'};
            color: white;
            padding: 12px 20px;
            border-radius: 8px;
            margin-bottom: 10px;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
            transform: translateX(100%);
            transition: transform 0.3s ease;
            pointer-events: auto;
            font-size: 14px;
            max-width: 300px;
        `;
        notification.textContent = message;
        
        const container = document.getElementById('notification-container');
        container.appendChild(notification);
        
        // Animate in
        setTimeout(() => {
            notification.style.transform = 'translateX(0)';
        }, 100);
        
        // Auto remove after 3 seconds
        setTimeout(() => {
            notification.style.transform = 'translateX(100%)';
            setTimeout(() => {
                if (notification.parentNode) {
                    notification.parentNode.removeChild(notification);
                }
            }, 300);
        }, 3000);
    }
}

// Initialize the chatbot when the page loads
document.addEventListener('DOMContentLoaded', () => {
    new ChatBot();
});