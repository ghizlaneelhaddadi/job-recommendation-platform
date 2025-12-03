// main.js complet - Version corrigée

// Variables globales
let userSkills = [];
let mockJobs = [];
let mockFormations = [];

document.addEventListener('DOMContentLoaded', function() {
    loadMockData();
    setupEventListeners();
    handleScroll();
    if (document.getElementById('jobsContainer')) loadJobs();
    if (document.getElementById('formationsContainer')) loadFormations();
    loadUserData();
});

async function saveProfile() {
    try {
        const formData = {
            fullName: document.getElementById('fullName').value,
            email: document.getElementById('email').value,
            phone: document.getElementById('phone').value,
            city: document.getElementById('city').value,
            about: document.getElementById('about').value,
            skills: userSkills,
            experienceLevel: document.getElementById('experienceLevel').value,
            education: document.getElementById('education')?.value || '',
            institution: document.getElementById('institution')?.value || '',
            graduationYear: document.getElementById('graduationYear')?.value || '',
            sector: document.getElementById('sector')?.value || '',
            goals: document.getElementById('goals')?.value || '',
            minSalary: document.getElementById('minSalary')?.value || '',
            contractType: document.getElementById('contractType')?.value || '',
            preferredCities: document.getElementById('preferredCities')?.value || '',
            companySize: document.getElementById('companySize')?.value || '',
            workRemote: document.getElementById('remote').checked,
            workHybrid: document.getElementById('hybrid').checked,
            workOnsite: document.getElementById('onsite').checked
        };

        console.log("Données à sauvegarder:", formData);

        const response = await fetch('/api/save_profile', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(formData)
        });

        const result = await response.json();
        
        if (result.status === 'success') {
            showMessage('Profil sauvegardé avec succès!', 'success');
            return true;
        } else {
            showMessage(result.message || 'Erreur lors de la sauvegarde', 'error');
            return false;
        }
    } catch (error) {
        console.error('Erreur:', error);
        showMessage('Erreur réseau lors de la sauvegarde', 'error');
        return false;
    }
}
// Modifiez les écouteurs d'événements pour utiliser saveProfile
function setupEventListeners() {
    document.getElementById('navToggle')?.addEventListener('click', function() {
        document.getElementById('navLinks')?.classList.toggle('active');
    });

    // Formulaire Personnel
    document.getElementById('personalForm')?.addEventListener('submit', async function(e) {
        e.preventDefault();
        await saveProfile();
    });

    // Formulaire Compétences
    document.getElementById('skillsForm')?.addEventListener('submit', async function(e) {
        e.preventDefault();
        await saveProfile();
    });

    // Formulaire Expérience
    document.getElementById('experienceForm')?.addEventListener('submit', async function(e) {
        e.preventDefault();
        await saveProfile();
    });

    // Formulaire Préférences
    document.getElementById('preferencesForm')?.addEventListener('submit', async function(e) {
        e.preventDefault();
        await saveProfile();
    });

    // Autres écouteurs...
    document.getElementById('jobSearch')?.addEventListener('input', filterJobs);
    document.getElementById('jobFilter')?.addEventListener('change', filterJobs);
    window.addEventListener('scroll', handleScroll);
}

// [Le reste de votre code existant reste inchangé...]
function handleScroll() {
    const navbar = document.getElementById('navbar');
    if (navbar) {
        if (window.scrollY > 50) navbar.classList.add('scrolled');
        else navbar.classList.remove('scrolled');
    }
}


function addSkill() {
    const skillInput = document.getElementById('skillInput');
    const skillValue = skillInput.value.trim();

    if (skillValue && !userSkills.includes(skillValue)) {
        userSkills.push(skillValue);
        updateSkillsDisplay();
        skillInput.value = '';
        showMessage('Compétence ajoutée avec succès!', 'success');
    }
}

function removeSkill(skill) {
    userSkills = userSkills.filter(s => s !== skill);
    updateSkillsDisplay();
}

function updateSkillsDisplay() {
    const container = document.getElementById('skillsContainer');
    container.innerHTML = '';

    userSkills.forEach(skill => {
        const skillTag = document.createElement('div');
        skillTag.className = 'skill-tag';
        skillTag.innerHTML = `
            ${skill}
            <button type="button" onclick="removeSkill('${skill}')">
                <i class="fas fa-times"></i>
            </button>
        `;
        container.appendChild(skillTag);
    });
}

function savePersonalInfo() {
    setTimeout(() => {
        showMessage('Informations personnelles sauvegardées!', 'success');
        updateProfileScore();
    }, 500);
}

function saveSkills() {
    setTimeout(() => {
        showMessage('Compétences sauvegardées!', 'success');
        updateProfileScore();
    }, 500);
}

function saveExperience() {
    setTimeout(() => {
        showMessage('Expérience sauvegardée!', 'success');
        updateProfileScore();
    }, 500);
}

function savePreferences() {
    setTimeout(() => {
        showMessage('Préférences sauvegardées!', 'success');
        updateProfileScore();
    }, 500);
}

function showMessage(message, type) {
    const messageEl = document.createElement('div');
    messageEl.className = `message message-${type}`;
    messageEl.innerHTML = `
        <div class="message-content">
            <i class="fas fa-${type === 'success' ? 'check-circle' : 'exclamation-circle'}"></i>
            <span>${message}</span>
        </div>
        <button class="message-close" onclick="this.parentElement.remove()">
            <i class="fas fa-times"></i>
        </button>
    `;
    document.body.appendChild(messageEl);
    setTimeout(() => messageEl.remove(), 5000);
}

function loadMockData() {
    mockJobs = [
        { id: 1, title: 'Data Scientist Senior', company: 'TechCorp', location: 'Paris', salary: '70K€', type: 'CDI', skills: ['Python'], description: '...', match: 94, isRecommended: true, postedDate: '2025-06-18' },
        { id: 2, title: 'Développeur Full Stack', company: 'StartupTech', location: 'Lyon', salary: '55K€', type: 'CDI', skills: ['React'], description: '...', match: 87, isRecommended: true, postedDate: '2025-06-19' }
    ];

    mockFormations = [
        { id: 1, title: 'Formation IA', provider: 'DataScience Academy', duration: '3 mois', level: 'Intermédiaire', price: '2500€', rating: 4.8, description: '...', skills: ['Python'], isRecommended: true }
    ];
}

function createJobCard(job) {
    const card = document.createElement('div');
    card.className = 'job-card';
    card.innerHTML = `
        <h3>${job.title}</h3>
        <p>${job.company} - ${job.location}</p>
        <p>${job.salary} - ${job.type}</p>
        <p>${job.description}</p>
    `;
    return card;
}

function loadFormations() {
    const container = document.getElementById('formationsContainer');
    container.innerHTML = '';
    mockFormations.forEach(f => container.appendChild(createFormationCard(f)));
}

function createFormationCard(formation) {
    const card = document.createElement('div');
    card.className = 'formation-card';
    card.innerHTML = `
        <h3>${formation.title}</h3>
        <p>${formation.provider} - ${formation.duration}</p>
        <p>${formation.level} - ${formation.price}</p>
        <p>${formation.description}</p>
    `;
    return card;
}

function filterJobs() {
    const searchTerm = document.getElementById('jobSearch').value.toLowerCase();
    const filterValue = document.getElementById('jobFilter').value;

    let filteredJobs = [...mockJobs];

    if (searchTerm) {
        filteredJobs = filteredJobs.filter(job =>
            job.title.toLowerCase().includes(searchTerm) ||
            job.company.toLowerCase().includes(searchTerm) ||
            job.skills.some(skill => skill.toLowerCase().includes(searchTerm))
        );
    }

    switch (filterValue) {
        case 'recommended':
            filteredJobs = filteredJobs.filter(job => job.isRecommended);
            break;
        case 'recent':
            filteredJobs.sort((a, b) => new Date(b.postedDate) - new Date(a.postedDate));
            break;
        case 'high-match':
            filteredJobs = filteredJobs.filter(job => job.match >= 80);
            filteredJobs.sort((a, b) => b.match - a.match);
            break;
    }

    const container = document.getElementById('jobsContainer');
    container.innerHTML = '';
    filteredJobs.forEach(job => container.appendChild(createJobCard(job)));
}

function loadUserData() {
    const savedData = localStorage.getItem('jobSmartUserData');
    if (!savedData) return;
    const data = JSON.parse(savedData);
    if (data.skills) {
        userSkills = data.skills.userSkills || [];
        updateSkillsDisplay();
    }
}

function updateProfileScore() {
    // Pour simplifier, on met une note fixe pour la démo
    const score = 80;
    document.getElementById('profileScore')?.textContent = `${score}%`;
    document.querySelector('#analytics .progress-fill')?.style.setProperty('width', `${score}%`);
    saveUserData();
}

function saveUserData() {
    const data = {
        skills: {
            userSkills: userSkills,
            experienceLevel: document.getElementById('experienceLevel')?.value || ''
        }
    };
    localStorage.setItem('jobSmartUserData', JSON.stringify(data));
}
