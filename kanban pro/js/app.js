class KanbanApp {
    constructor() {
        this.tasks = JSON.parse(localStorage.getItem('kanban_tasks')) || [];
        this.theme = localStorage.getItem('kanban_theme') || 'light';
        this.currentSection = 'dashboard';
        
        // DOM Elements
        this.elements = {
            sidebarLinks: document.querySelectorAll('.nav-link'),
            sections: document.querySelectorAll('.content-section'),
            sectionTitle: document.getElementById('section-title'),
            themeToggle: document.getElementById('theme-toggle'),
            btnOpenModal: document.getElementById('btn-open-task-modal'),
            btnCloseModal: document.getElementById('btn-close-modal'),
            taskModal: document.getElementById('task-modal'),
            taskForm: document.getElementById('task-form'),
            taskListContainers: document.querySelectorAll('.task-list'),
            filterPriority: document.getElementById('filter-priority'),
            stats: {
                total: document.getElementById('stat-total'),
                todo: document.getElementById('stat-todo'),
                doing: document.getElementById('stat-doing'),
                done: document.getElementById('stat-done')
            }
        };

        this.init();
    }

    init() {
        this.applyTheme();
        this.bindEvents();
        this.render();
    }

    applyTheme() {
        document.documentElement.setAttribute('data-theme', this.theme);
        localStorage.setItem('kanban_theme', this.theme);
    }

    bindEvents() {
        // Navigation
        this.elements.sidebarLinks.forEach(link => {
            link.addEventListener('click', (e) => {
                e.preventDefault();
                const section = e.target.getAttribute('data-section');
                this.switchSection(section);
            });
        });

        // Theme Toggle
        this.elements.themeToggle.addEventListener('click', () => {
            this.theme = this.theme === 'light' ? 'dark' : 'light';
            this.applyTheme();
        });

        // Modal
        this.elements.btnOpenModal.addEventListener('click', () => this.openModal());
        this.elements.btnCloseModal.addEventListener('click', () => this.closeModal());

        // Form Submit
        this.elements.taskForm.addEventListener('submit', (e) => this.handleFormSubmit(e));

        // Filter
        this.elements.filterPriority.addEventListener('change', () => this.render());

        // Drag and Drop
        this.setupDragAndDrop();

        // Close modal on click outside
        this.elements.taskModal.addEventListener('click', (e) => {
            if (e.target === this.elements.taskModal) this.closeModal();
        });
    }

    switchSection(sectionId) {
        this.currentSection = sectionId;
        
        // Update UI links
        this.elements.sidebarLinks.forEach(link => {
            link.classList.toggle('active', link.getAttribute('data-section') === sectionId);
        });

        // Update Title
        this.elements.sectionTitle.textContent = 
            sectionId === 'dashboard' ? 'Dashboard' : 'Quadro Kanban';

        // Update Sections visibility
        this.elements.sections.forEach(section => {
            section.classList.toggle('active', section.id === `${sectionId}-section`);
        });

        this.render();
    }

    openModal(task = null) {
        const title = document.getElementById('modal-title');
        const form = this.elements.taskForm;
        
        if (task) {
            title.textContent = 'Editar Tarefa';
            form.elements['task-id'].value = task.id;
            form.elements['task-title'].value = task.title;
            form.elements['task-desc'].value = task.description;
            form.elements['task-priority'].value = task.priority;
        } else {
            title.textContent = 'Nova Tarefa';
            form.reset();
            form.elements['task-id'].value = '';
        }
        
        this.elements.taskModal.classList.add('active');
    }

    closeModal() {
        this.elements.taskModal.classList.remove('active');
        this.elements.taskForm.reset();
    }

    handleFormSubmit(e) {
        e.preventDefault();
        
        const formData = new FormData(this.elements.taskForm);
        const id = document.getElementById('task-id').value;
        
        const taskData = {
            id: id ? parseInt(id) : Date.now(),
            title: document.getElementById('task-title').value,
            description: document.getElementById('task-desc').value,
            priority: document.getElementById('task-priority').value,
            status: id ? this.tasks.find(t => t.id === parseInt(id)).status : 'todo'
        };

        if (id) {
            // Update existing
            this.tasks = this.tasks.map(t => t.id === parseInt(id) ? taskData : t);
        } else {
            // Add new
            this.tasks.push(taskData);
        }

        this.saveAndRender();
        this.closeModal();
    }

    deleteTask(id) {
        if (confirm('Deseja excluir esta tarefa?')) {
            this.tasks = this.tasks.filter(t => t.id !== id);
            this.saveAndRender();
        }
    }

    saveAndRender() {
        localStorage.setItem('kanban_tasks', JSON.stringify(this.tasks));
        this.render();
    }

    render() {
        this.renderStats();
        this.renderKanban();
    }

    renderStats() {
        const stats = {
            total: this.tasks.length,
            todo: this.tasks.filter(t => t.status === 'todo').length,
            doing: this.tasks.filter(t => t.status === 'doing').length,
            done: this.tasks.filter(t => t.status === 'done').length
        };

        this.elements.stats.total.textContent = stats.total;
        this.elements.stats.todo.textContent = stats.todo;
        this.elements.stats.doing.textContent = stats.doing;
        this.elements.stats.done.textContent = stats.done;
    }

    renderKanban() {
        const filterValue = this.elements.filterPriority.value;

        // Clear lists
        this.elements.taskListContainers.forEach(container => container.innerHTML = '');

        this.tasks.forEach(task => {
            // Apply Filter
            if (filterValue !== 'all' && task.priority !== filterValue) return;

            const card = this.createTaskCard(task);
            const container = this.elements.taskListContainers[Array.from(this.elements.taskListContainers).indexOf(document.querySelector(`[data-status="${task.status}"] .task-list`))];
            
            // Correct mapping of status to container
            const statusToContainerMap = {
                'todo': 'todo',
                'doing': 'doing',
                'done': 'done'
            };

            const targetContainer = document.querySelector(`[data-status="${task.status}"] .task-list`);
            if (targetContainer) {
                targetContainer.appendChild(card);
            }
        });

        // Update counts in headers
        this.updateColumnCounts();
    }

    createTaskCard(task) {
        const card = document.createElement('div');
        card.className = 'task-card';
        card.draggable = true;
        card.dataset.id = task.id;
        card.innerHTML = `
            <h4>${this.escapeHtml(task.title)}</h4>
            <p>${this.escapeHtml(task.description)}</p>
            <div class="priority-tag priority-${task.priority}">${task.priority.toUpperCase()}</div>
            <div class="card-actions" style="margin-top: 10px; display: flex; gap: 5px;">
                <button class="btn-mini edit-btn" style="font-size: 10px; cursor:pointer">Editar</button>
                <button class="btn-mini delete-btn" style="font-size: 10px; cursor:pointer; color: red;">Excluir</button>
            </div>
        `;

        card.querySelector('.edit-btn').onclick = (e) => {
            e.stopPropagation();
            this.openModal(task);
        };

        card.querySelector('.delete-btn').onclick = (e) => {
            e.stopPropagation();
            this.deleteTask(task.id);
        };

        card.addEventListener('dragstart', () => card.classList.add('dragging'));
        card.addEventListener('dragend', () => card.classList.remove('dragging'));

        return card;
    }

    updateColumnCounts() {
        document.querySelectorAll('.kanban-column').forEach(col => {
            const status = col.getAttribute('data-status');
            const count = this.tasks.filter(t => t.status === status).length;
            col.querySelector('.task-count').textContent = count;
        });
    }

    setupDragAndDrop() {
        this.elements.taskListContainers.forEach(container => {
            container.addEventListener('dragover', e => {
                e.preventDefault();
                container.classList.add('drag-over');
            });

            container.addEventListener('dragleave', () => {
                container.classList.remove('drag-over');
            });

            container.addEventListener('drop', e => {
                e.preventDefault();
                const draggingCard = document.querySelector('.dragging');
                if (!draggingCard) return;

                const taskId = parseInt(draggingCard.dataset.id);
                const newStatus = container.closest('.kanban-column').getAttribute('data-status');

                this.tasks = this.tasks.map(t => {
                    if (t.id === taskId) {
                        return { ...t, status: newStatus };
                    }
                    return t;
                });

                this.saveAndRender();
            });
        });
    }

    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
}

// Initialize app
document.addEventListener('DOMContentLoaded', () => {
    window.app = new KanbanApp();
});
