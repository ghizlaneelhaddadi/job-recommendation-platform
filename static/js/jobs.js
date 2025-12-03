// Configuration globale
let jobsConfig = {
    currentPage: 1,
    jobsPerPage: 10,
    totalJobs: 0,
    currentFilter: 'all',
    currentSearch: '',
    advancedFilters: {},
    currentUserId: 1 // ID utilisateur par défaut
};

// Variables globales
let allJobs = [];
let filteredJobs = [];

// Initialisation au chargement de la page
document.addEventListener('DOMContentLoaded', function() {
    console.log('Page jobs chargée');
    initializeJobsPage();
});

async function initializeJobsPage() {
    try {
        console.log('Initialisation de la page jobs...');
        
        // Charger les emplois
        await loadJobs();
        
        // Initialiser les écouteurs d'événements
        initializeEventListeners();
        
        // Mettre à jour les statistiques
        updateHeroStats();
        
    } catch (error) {
        console.error('Erreur lors de l\'initialisation:', error);
        showError('Erreur lors du chargement de la page');
    }
}

function initializeEventListeners() {
    // Filtre de type d'emploi
    const jobFilter = document.getElementById('jobFilter');
    if (jobFilter) {
        jobFilter.addEventListener('change', function() {
            jobsConfig.currentFilter = this.value;
            jobsConfig.currentPage = 1;
            applyFilters();
        });
    }

    // Recherche
    const jobSearch = document.getElementById('jobSearch');
    if (jobSearch) {
        jobSearch.addEventListener('input', debounce(function() {
            jobsConfig.currentSearch = this.value;
            jobsConfig.currentPage = 1;
            applyFilters();
        }, 500));
    }

    // Tri
    const sortBy = document.getElementById('sortBy');
    if (sortBy) {
        sortBy.addEventListener('change', function() {
            sortJobs(this.value);
        });
    }
}

// Fonction pour charger les emplois depuis l'API
async function loadJobs() {
    try {
        console.log('Chargement des emplois...');
        showLoading();

        const params = new URLSearchParams({
            user_id: jobsConfig.currentUserId,
            filter: jobsConfig.currentFilter,
            search: jobsConfig.currentSearch,
            page: jobsConfig.currentPage,
            per_page: jobsConfig.jobsPerPage
        });

        const response = await fetch(`/api/jobs?${params}`);
        
        if (!response.ok) {
            throw new Error(`Erreur HTTP: ${response.status}`);
        }

        const data = await response.json();
        console.log('Données reçues:', data);

        if (data.error) {
            throw new Error(data.error);
        }

        // Mettre à jour les données
        allJobs = data.jobs || [];
        filteredJobs = [...allJobs];
        jobsConfig.totalJobs = data.total || 0;
        jobsConfig.currentUserId = data.user_id || 1;

        // Afficher les emplois
        displayJobs();
        updatePagination();
        updateResultsHeader();

    } catch (error) {
        console.error('Erreur lors du chargement des emplois:', error);
        showError(`Erreur lors du chargement des emplois: ${error.message}`);
    }
}

// Fonction pour afficher les emplois
function displayJobs() {
    const container = document.getElementById('jobsContainer');
    if (!container) {
        console.error('Container jobsContainer non trouvé');
        return;
    }

    if (!filteredJobs || filteredJobs.length === 0) {
        container.innerHTML = `
            <div class="no-jobs">
                <i class="fas fa-search fa-3x" style="color: #ccc; margin-bottom: 1rem;"></i>
                <h3>Aucun emploi trouvé</h3>
                <p>Essayez de modifier vos critères de recherche ou vos filtres.</p>
                <button class="btn btn-primary" onclick="resetFilters()">
                    <i class="fas fa-refresh"></i>
                    Réinitialiser les filtres
                </button>
            </div>
        `;
        return;
    }

    const jobsHTML = filteredJobs.map(job => createJobCard(job)).join('');
    container.innerHTML = jobsHTML;
}

// Fonction pour créer une carte d'emploi
function createJobCard(job) {
    const matchScore = job.match_score || 0;
    const matchClass = matchScore >= 3 ? 'high-match' : matchScore >= 1 ? 'medium-match' : '';
    const matchBadge = matchScore >= 1 ? `<span class="match-badge">${matchScore >= 3 ? '🎯 Parfait' : '⭐ Bon'} match</span>` : '';
    
    const remoteText = job.teletravail === 'Oui' ? '<span class="job-remote">🏠 Télétravail</span>' : '';
    
    return `
        <div class="job-card ${matchClass}" data-job-id="${job.id}">
            <div class="job-header">
                <div>
                    <h3 class="job-title">${escapeHtml(job.title || 'Titre non spécifié')}</h3>
                    <div class="job-company">
                        <i class="fas fa-building"></i>
                        <span>${escapeHtml(job.company || 'Entreprise non spécifiée')}</span>
                    </div>
                    <div class="job-location">
                        <i class="fas fa-map-marker-alt"></i>
                        <span>${escapeHtml(job.location || 'Localisation non spécifiée')}</span>
                    </div>
                </div>
                <div class="job-actions">
                    ${matchBadge}
                    <button class="btn btn-outline btn-sm" onclick="saveJob(${job.id})" title="Sauvegarder">
                        <i class="fas fa-bookmark"></i>
                    </button>
                </div>
            </div>
            
            <div class="job-meta">
                ${job.domaine ? `<span><i class="fas fa-tag"></i> ${escapeHtml(job.domaine)}</span>` : ''}
                ${job.experience ? `<span><i class="fas fa-user-tie"></i> ${escapeHtml(job.experience)}</span>` : ''}
                ${job.type_contrat ? `<span><i class="fas fa-file-contract"></i> ${escapeHtml(job.type_contrat)}</span>` : ''}
                ${remoteText}
            </div>
            
            ${job.description ? `
            <div class="job-description">
                <p>${escapeHtml(job.description)}</p>
            </div>
            ` : ''}
            
            ${job.competences ? `
            <div class="job-skills">
                <strong><i class="fas fa-tools"></i> Compétences requises :</strong>
                <p>${escapeHtml(job.competences)}</p>
            </div>
            ` : ''}
            
            <div class="job-footer">
                <div class="job-posted">
                    <i class="fas fa-calendar-alt"></i>
                    <span>Il y a quelques jours</span>
                </div>
                <div class="job-actions-footer">
                    <button class="btn btn-outline btn-sm" onclick="viewJobDetails(${job.id})">
                        <i class="fas fa-eye"></i>
                        Voir détails
                    </button>
                    <button class="btn btn-primary btn-sm" onclick="applyToJob(${job.id})">
                        <i class="fas fa-paper-plane"></i>
                        Postuler
                    </button>
                </div>
            </div>
        </div>
    `;
}

// Fonction pour appliquer les filtres
function applyFilters() {
    console.log(`Filtres appliqués - Type: ${jobsConfig.currentFilter}, Recherche: ${jobsConfig.currentSearch}`);
    loadJobs(); // Recharger avec les nouveaux filtres
}

// Fonction pour trier les emplois
function sortJobs(criteria) {
    if (!filteredJobs || filteredJobs.length === 0) return;

    switch (criteria) {
        case 'relevance':
            filteredJobs.sort((a, b) => (b.match_score || 0) - (a.match_score || 0));
            break;
        case 'date':
            filteredJobs.sort((a, b) => (b.id || 0) - (a.id || 0)); // Tri par ID décroissant
            break;
        case 'company':
            filteredJobs.sort((a, b) => (a.company || '').localeCompare(b.company || ''));
            break;
        case 'location':
            filteredJobs.sort((a, b) => (a.location || '').localeCompare(b.location || ''));
            break;
    }

    displayJobs();
}

// Fonction pour mettre à jour les statistiques du hero
function updateHeroStats() {
    const totalJobsElement = document.getElementById('totalJobs');
    const matchingJobsElement = document.getElementById('matchingJobs');
    
    if (totalJobsElement) {
        animateNumber(totalJobsElement, jobsConfig.totalJobs);
    }
    
    if (matchingJobsElement) {
        const matchingCount = filteredJobs.filter(job => (job.match_score || 0) >= 1).length;
        animateNumber(matchingJobsElement, matchingCount);
    }
}

// Fonction pour mettre à jour l'en-tête des résultats
function updateResultsHeader() {
    const resultsHeader = document.getElementById('resultsHeader');
    const resultsCount = document.getElementById('resultsCount');
    
    if (resultsHeader && resultsCount) {
        resultsHeader.style.display = 'flex';
        resultsCount.textContent = filteredJobs.length;
    }
}

// Fonction pour mettre à jour la pagination
function updatePagination() {
    const paginationContainer = document.getElementById('paginationContainer');
    const paginationInfo = document.getElementById('paginationInfo');
    const prevButton = document.getElementById('prevPage');
    const nextButton = document.getElementById('nextPage');
    
    if (!paginationContainer) return;
    
    const totalPages = Math.ceil(jobsConfig.totalJobs / jobsConfig.jobsPerPage);
    
    if (totalPages <= 1) {
        paginationContainer.style.display = 'none';
        return;
    }
    
    paginationContainer.style.display = 'flex';
    
    if (paginationInfo) {
        paginationInfo.textContent = `Page ${jobsConfig.currentPage} sur ${totalPages}`;
    }
    
    if (prevButton) {
        prevButton.disabled = jobsConfig.currentPage <= 1;
    }
    
    if (nextButton) {
        nextButton.disabled = jobsConfig.currentPage >= totalPages;
    }
}

// Fonctions de pagination
function previousPage() {
    if (jobsConfig.currentPage > 1) {
        jobsConfig.currentPage--;
        loadJobs();
    }
}

function nextPage() {
    const totalPages = Math.ceil(jobsConfig.totalJobs / jobsConfig.jobsPerPage);
    if (jobsConfig.currentPage < totalPages) {
        jobsConfig.currentPage++;
        loadJobs();
    }
}

// Fonctions pour les filtres avancés
function showAdvancedFilters() {
    const modal = document.getElementById('advancedFiltersModal');
    if (modal) {
        modal.style.display = 'flex';
    }
}

function closeAdvancedFilters() {
    const modal = document.getElementById('advancedFiltersModal');
    if (modal) {
        modal.style.display = 'none';
    }
}

function resetAdvancedFilters() {
    jobsConfig.advancedFilters = {};
    
    // Réinitialiser les champs du formulaire
    const filterInputs = ['domainFilter', 'contractFilter', 'locationFilter', 'experienceFilter', 'remoteFilter'];
    filterInputs.forEach(id => {
        const element = document.getElementById(id);
        if (element) {
            if (element.type === 'checkbox') {
                element.checked = false;
            } else {
                element.value = '';
            }
        }
    });
}

function applyAdvancedFilters() {
    // Récupérer les valeurs des filtres avancés
    jobsConfig.advancedFilters = {
        domain: document.getElementById('domainFilter')?.value || '',
        contract: document.getElementById('contractFilter')?.value || '',
        location: document.getElementById('locationFilter')?.value || '',
        experience: document.getElementById('experienceFilter')?.value || '',
        remote: document.getElementById('remoteFilter')?.checked || false
    };
    
    jobsConfig.currentPage = 1;
    closeAdvancedFilters();
    loadJobs();
}

// Fonction pour actualiser les emplois
function refreshJobs() {
    console.log('Actualisation des emplois...');
    loadJobs();
}

// Fonction pour charger les recommandations personnalisées
async function loadPersonalizedRecommendations() {
    try {
        jobsConfig.currentFilter = 'recommended';
        jobsConfig.currentPage = 1;
        await loadJobs();
        
        // Faire défiler vers les résultats
        document.getElementById('jobs').scrollIntoView({ 
            behavior: 'smooth' 
        });
        
    } catch (error) {
        console.error('Erreur lors du chargement des recommandations:', error);
        showError('Erreur lors du chargement des recommandations');
    }
}

// Actions sur les emplois
function saveJob(jobId) {
    console.log(`Sauvegarder l'emploi ${jobId}`);
    // TODO: Implémenter la sauvegarde
    showNotification('Emploi sauvegardé !', 'success');
}

function viewJobDetails(jobId) {
    console.log(`Voir détails de l'emploi ${jobId}`);
    // TODO: Implémenter la vue détaillée
}

function applyToJob(jobId) {
    console.log(`Postuler à l'emploi ${jobId}`);
    // TODO: Implémenter la candidature
    showNotification('Candidature envoyée !', 'success');
}

// Fonction pour réinitialiser tous les filtres
function resetFilters() {
    jobsConfig.currentFilter = 'all';
    jobsConfig.currentSearch = '';
    jobsConfig.currentPage = 1;
    jobsConfig.advancedFilters = {};
    
    // Réinitialiser les champs de l'interface
    const jobFilter = document.getElementById('jobFilter');
    const jobSearch = document.getElementById('jobSearch');
    
    if (jobFilter) jobFilter.value = 'all';
    if (jobSearch) jobSearch.value = '';
    
    resetAdvancedFilters();
    loadJobs();
}

// Fonctions utilitaires
function showLoading() {
    const container = document.getElementById('jobsContainer');
    if (container) {
        container.innerHTML = `
            <div class="loading-spinner">
                <i class="fas fa-spinner fa-spin fa-2x"></i>
                <p>Chargement des emplois...</p>
            </div>
        `;
    }
}

function showError(message) {
    const container = document.getElementById('jobsContainer');
    if (container) {
        container.innerHTML = `
            <div class="error-message">
                <i class="fas fa-exclamation-triangle fa-2x" style="color: #dc3545; margin-bottom: 1rem;"></i>
                <h3>Erreur</h3>
                <p>${message}</p>
                <button class="btn btn-primary" onclick="loadJobs()">
                    <i class="fas fa-refresh"></i>
                    Réessayer
                </button>
            </div>
        `;
    }
}

function showNotification(message, type = 'info') {
    // Créer une notification temporaire
    const notification = document.createElement('div');
    notification.className = `notification notification-${type}`;
    notification.innerHTML = `
        <i class="fas fa-${type === 'success' ? 'check' : 'info'}-circle"></i>
        <span>${message}</span>
    `;
    
    document.body.appendChild(notification);
    
    // Animation d'entrée
    setTimeout(() => notification.classList.add('show'), 10);
    
    // Supprimer après 3 secondes
    setTimeout(() => {
        notification.classList.remove('show');
        setTimeout(() => document.body.removeChild(notification), 300);
    }, 3000);
}

function animateNumber(element, targetNumber) {
    let currentNumber = 0;
    const increment = targetNumber / 50;
    const timer = setInterval(() => {
        currentNumber += increment;
        if (currentNumber >= targetNumber) {
            element.textContent = targetNumber;
            clearInterval(timer);
        } else {
            element.textContent = Math.floor(currentNumber);
        }
    }, 20);
}

function escapeHtml(text) {
    if (!text) return '';
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}