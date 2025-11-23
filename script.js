// D-Agent Interactive Features and Animations
class DAgentUI {
    constructor() {
        this.currentStep = 0;
        this.migrationSteps = [
            { icon: 'fas fa-search', title: 'Database Discovery', desc: 'AI analyzes source database structure' },
            { icon: 'fas fa-brain', title: 'Smart Mapping', desc: 'Intelligent schema mapping with ML' },
            { icon: 'fas fa-code', title: 'Code Generation', desc: 'Auto-generates migration scripts' },
            { icon: 'fas fa-rocket', title: 'Deployment', desc: 'Executes migration with monitoring' }
        ];
        
        this.chatMessages = [
            { type: 'bot', text: 'Hello! I\'m your AI Database Migration Assistant. How can I help you today?' },
            { type: 'user', text: 'I need to migrate my MySQL database to DB2' },
            { type: 'bot', text: 'Perfect! I can help you with that. Let me analyze your database structure first. Could you provide your connection details?' },
            { type: 'user', text: 'Sure, here are my database credentials' },
            { type: 'bot', text: 'Great! I\'ve analyzed your database. I found 15 tables, 3 views, and 8 stored procedures. I\'ll create an optimized migration plan for you. Would you like me to proceed?' }
        ];
        
        this.currentMessageIndex = 0;
        
        this.init();
    }
    
    init() {
        this.setupEventListeners();
        this.startMigrationAnimation();
        this.setupDemoSteps();
        this.setupChatPreview();
        this.setupScrollAnimations();
    }
    
    setupEventListeners() {
        // Navigation smooth scrolling
        document.querySelectorAll('.nav-link').forEach(link => {
            link.addEventListener('click', (e) => {
                e.preventDefault();
                const targetId = link.getAttribute('href').substring(1);
                const targetElement = document.getElementById(targetId);
                if (targetElement) {
                    targetElement.scrollIntoView({ 
                        behavior: 'smooth',
                        block: 'start'
                    });
                }
            });
        });
        
        // CTA button interactions
        document.querySelectorAll('.cta-button, .primary-button').forEach(button => {
            button.addEventListener('click', (e) => {
                if (button.textContent.includes('Try Demo') || button.textContent.includes('Start Migration') || button.textContent.includes('Try D-Agent')) {
                    e.preventDefault();
                    // Trigger the WatsonX chat widget
                    this.openWatsonXChat();
                }
            });
        });
        
        // Feature card hover effects
        document.querySelectorAll('.feature-card').forEach(card => {
            card.addEventListener('mouseenter', () => {
                card.style.transform = 'translateY(-8px) scale(1.02)';
                card.style.boxShadow = '0 20px 40px rgba(0, 0, 0, 0.15)';
            });
            
            card.addEventListener('mouseleave', () => {
                card.style.transform = 'translateY(0) scale(1)';
                card.style.boxShadow = '0 8px 25px rgba(0, 0, 0, 0.1)';
            });
        });
        
        // Demo step interactions
        document.querySelectorAll('.demo-step').forEach((step, index) => {
            step.addEventListener('click', () => {
                this.activateDemoStep(index);
            });
        });
    }
    
    startMigrationAnimation() {
        const steps = document.querySelectorAll('.flow-step');
        if (steps.length === 0) return;
        
        setInterval(() => {
            // Remove active class from all steps
            steps.forEach(step => step.classList.remove('active'));
            
            // Add active class to current step
            steps[this.currentStep].classList.add('active');
            
            // Move to next step
            this.currentStep = (this.currentStep + 1) % steps.length;
        }, 2000);
    }
    
    setupDemoSteps() {
        const demoSteps = [
            {
                title: 'Connect Database',
                desc: 'Securely connect to your source database with encrypted credentials',
                action: () => this.simulateDatabaseConnection()
            },
            {
                title: 'Analyze Schema',
                desc: 'AI analyzes tables, relationships, and data types automatically',
                action: () => this.simulateSchemaAnalysis()
            },
            {
                title: 'Generate Scripts',
                desc: 'Smart code generation creates optimized migration scripts',
                action: () => this.simulateCodeGeneration()
            },
            {
                title: 'Execute Migration',
                desc: 'Monitored execution with real-time progress and rollback options',
                action: () => this.simulateMigrationExecution()
            }
        ];
        
        // Populate demo steps
        const demoContainer = document.querySelector('.demo-steps');
        if (demoContainer) {
            demoContainer.innerHTML = demoSteps.map((step, index) => `
                <div class="demo-step ${index === 0 ? 'active' : ''}" data-step="${index}">
                    <div class="step-number">${index + 1}</div>
                    <div class="step-content">
                        <h4>${step.title}</h4>
                        <p>${step.desc}</p>
                    </div>
                </div>
            `).join('');
            
            // Add click listeners to demo steps
            document.querySelectorAll('.demo-step').forEach((step, index) => {
                step.addEventListener('click', () => {
                    this.activateDemoStep(index);
                    demoSteps[index].action();
                });
            });
        }
    }
    
    activateDemoStep(stepIndex) {
        document.querySelectorAll('.demo-step').forEach(step => {
            step.classList.remove('active');
        });
        
        const targetStep = document.querySelector(`[data-step="${stepIndex}"]`);
        if (targetStep) {
            targetStep.classList.add('active');
        }
        
        // Update chat preview based on step
        this.updateChatPreviewForStep(stepIndex);
    }
    
    setupChatPreview() {
        const chatContainer = document.querySelector('.chat-messages');
        if (!chatContainer) return;
        
        // Clear existing messages
        chatContainer.innerHTML = '';
        
        // Add initial message
        this.addChatMessage(this.chatMessages[0]);
        
        // Start message animation
        setTimeout(() => {
            this.animateNextMessage();
        }, 1500);
    }
    
    addChatMessage(message) {
        const chatContainer = document.querySelector('.chat-messages');
        if (!chatContainer) return;
        
        const messageElement = document.createElement('div');
        messageElement.className = `message ${message.type}`;
        messageElement.innerHTML = `
            <div class="message-content">
                ${message.text}
            </div>
        `;
        
        messageElement.style.opacity = '0';
        messageElement.style.transform = 'translateY(20px)';
        chatContainer.appendChild(messageElement);
        
        // Animate message appearance
        setTimeout(() => {
            messageElement.style.transition = 'all 0.3s ease';
            messageElement.style.opacity = '1';
            messageElement.style.transform = 'translateY(0)';
        }, 100);
        
        // Scroll to bottom
        chatContainer.scrollTop = chatContainer.scrollHeight;
    }
    
    animateNextMessage() {
        if (this.currentMessageIndex < this.chatMessages.length - 1) {
            this.currentMessageIndex++;
            
            // Add typing indicator for bot messages
            if (this.chatMessages[this.currentMessageIndex].type === 'bot') {
                this.showTypingIndicator();
                setTimeout(() => {
                    this.hideTypingIndicator();
                    this.addChatMessage(this.chatMessages[this.currentMessageIndex]);
                    
                    setTimeout(() => {
                        this.animateNextMessage();
                    }, 2000);
                }, 1000);
            } else {
                this.addChatMessage(this.chatMessages[this.currentMessageIndex]);
                setTimeout(() => {
                    this.animateNextMessage();
                }, 1500);
            }
        }
    }
    
    showTypingIndicator() {
        const chatContainer = document.querySelector('.chat-messages');
        if (!chatContainer) return;
        
        const typingElement = document.createElement('div');
        typingElement.className = 'message bot typing-indicator';
        typingElement.innerHTML = `
            <div class="message-content">
                <div class="typing-dots">
                    <span></span>
                    <span></span>
                    <span></span>
                </div>
            </div>
        `;
        
        chatContainer.appendChild(typingElement);
        chatContainer.scrollTop = chatContainer.scrollHeight;
    }
    
    hideTypingIndicator() {
        const typingIndicator = document.querySelector('.typing-indicator');
        if (typingIndicator) {
            typingIndicator.remove();
        }
    }
    
    updateChatPreviewForStep(stepIndex) {
        const stepMessages = [
            [
                { type: 'bot', text: 'Let\'s start by connecting to your database. What type of database are you migrating from?' },
                { type: 'user', text: 'I have a MySQL 8.0 database' },
                { type: 'bot', text: 'Perfect! Please provide your connection details. All credentials are encrypted and secure.' }
            ],
            [
                { type: 'bot', text: '🔍 Analyzing your database schema...' },
                { type: 'bot', text: 'Found: 15 tables, 3 views, 8 stored procedures, 142 relationships' },
                { type: 'bot', text: 'Identifying optimal migration strategy for each component.' }
            ],
            [
                { type: 'bot', text: '⚙️ Generating migration scripts...' },
                { type: 'bot', text: 'Created DDL scripts, data migration queries, and validation tests' },
                { type: 'bot', text: 'All scripts are optimized for DB2 LUW performance.' }
            ],
            [
                { type: 'bot', text: '🚀 Ready to execute migration!' },
                { type: 'user', text: 'Proceed with migration' },
                { type: 'bot', text: 'Migration started. Real-time monitoring enabled. ETA: 45 minutes.' }
            ]
        ];
        
        const chatContainer = document.querySelector('.chat-messages');
        if (!chatContainer) return;
        
        chatContainer.innerHTML = '';
        
        stepMessages[stepIndex].forEach((message, index) => {
            setTimeout(() => {
                this.addChatMessage(message);
            }, index * 800);
        });
    }
    
    setupScrollAnimations() {
        const observerOptions = {
            threshold: 0.1,
            rootMargin: '0px 0px -100px 0px'
        };
        
        const observer = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    entry.target.style.opacity = '1';
                    entry.target.style.transform = 'translateY(0)';
                    
                    // Special animations for specific elements
                    if (entry.target.classList.contains('feature-card')) {
                        entry.target.style.transitionDelay = `${Math.random() * 0.3}s`;
                    }
                }
            });
        }, observerOptions);
        
        // Observe elements for scroll animations
        document.querySelectorAll('.feature-card, .demo-step, .arch-component').forEach(el => {
            el.style.opacity = '0';
            el.style.transform = 'translateY(30px)';
            el.style.transition = 'all 0.6s ease';
            observer.observe(el);
        });
    }
    
    openWatsonXChat() {
        // Try to access the WatsonX chat instance and open it
        if (window.wxoChatInstance) {
            console.log('Opening WatsonX chat widget...');
            try {
                // If the chat has a show or open method, use it
                if (typeof window.wxoChatInstance.show === 'function') {
                    window.wxoChatInstance.show();
                } else if (typeof window.wxoChatInstance.open === 'function') {
                    window.wxoChatInstance.open();
                } else {
                    // Fallback: try to click the chat launcher button
                    this.clickChatLauncher();
                }
            } catch (error) {
                console.log('Error opening chat widget, trying launcher click:', error);
                this.clickChatLauncher();
            }
        } else {
            console.log('Chat instance not ready, trying launcher click...');
            this.clickChatLauncher();
        }
    }
    
    clickChatLauncher() {
        // Try to find and click the WatsonX chat launcher button
        const selectors = [
            '[data-testid="chat-launcher"]',
            '.chat-launcher',
            '#chat-launcher', 
            '[class*="launcher"]',
            '[class*="chat"]',
            'button[aria-label*="chat" i]',
            'button[title*="chat" i]',
            '[role="button"][aria-label*="chat" i]'
        ];
        
        for (const selector of selectors) {
            const launcher = document.querySelector(selector);
            if (launcher) {
                console.log(`Found chat launcher with selector: ${selector}`);
                launcher.click();
                return;
            }
        }
        
        // If no launcher found, scroll to chat container area
        console.log('No chat launcher found, scrolling to chat area...');
        const chatContainer = document.getElementById('chat-widget-container');
        if (chatContainer) {
            chatContainer.scrollIntoView({ 
                behavior: 'smooth',
                block: 'center'
            });
            
            // Add a visual highlight to show where the chat will appear
            chatContainer.style.border = '3px solid #2563eb';
            chatContainer.style.borderRadius = '12px';
            chatContainer.style.padding = '10px';
            chatContainer.style.transition = 'all 0.3s ease';
            
            setTimeout(() => {
                chatContainer.style.border = '';
                chatContainer.style.padding = '';
            }, 2000);
        }
    }
    
    // Demo simulation methods
    simulateDatabaseConnection() {
        console.log('Simulating database connection...');
        this.showStatusUpdate('🔗 Connecting to MySQL database...');
        setTimeout(() => {
            this.showStatusUpdate('✅ Connection established successfully!');
        }, 2000);
    }
    
    simulateSchemaAnalysis() {
        console.log('Simulating schema analysis...');
        this.showStatusUpdate('🔍 Analyzing database schema...');
        setTimeout(() => {
            this.showStatusUpdate('📊 Analysis complete: 15 tables, 3 views, 8 procedures');
        }, 3000);
    }
    
    simulateCodeGeneration() {
        console.log('Simulating code generation...');
        this.showStatusUpdate('⚙️ Generating migration scripts...');
        setTimeout(() => {
            this.showStatusUpdate('📝 Generated 247 lines of optimized DB2 code');
        }, 2500);
    }
    
    simulateMigrationExecution() {
        console.log('Simulating migration execution...');
        this.showStatusUpdate('🚀 Starting migration execution...');
        setTimeout(() => {
            this.showStatusUpdate('✅ Migration completed successfully!');
        }, 4000);
    }
    
    showStatusUpdate(message) {
        // This could show a toast notification or update a status area
        console.log('Status:', message);
        
        // You could implement a toast notification system here
        this.showToast(message);
    }
    
    showToast(message) {
        // Create toast if it doesn't exist
        let toast = document.querySelector('.status-toast');
        if (!toast) {
            toast = document.createElement('div');
            toast.className = 'status-toast';
            toast.style.cssText = `
                position: fixed;
                top: 100px;
                right: 20px;
                background: linear-gradient(135deg, #2563eb, #1d4ed8);
                color: white;
                padding: 16px 24px;
                border-radius: 12px;
                box-shadow: 0 8px 25px rgba(37, 99, 235, 0.3);
                z-index: 2000;
                transform: translateX(400px);
                transition: all 0.3s ease;
                font-weight: 500;
                max-width: 300px;
            `;
            document.body.appendChild(toast);
        }
        
        toast.textContent = message;
        
        // Show toast
        setTimeout(() => {
            toast.style.transform = 'translateX(0)';
        }, 100);
        
        // Hide toast after delay
        setTimeout(() => {
            toast.style.transform = 'translateX(400px)';
        }, 3000);
    }
    
    // Utility methods
    animateCounter(element, target, duration = 2000) {
        const start = 0;
        const increment = target / (duration / 16);
        let current = start;
        
        const timer = setInterval(() => {
            current += increment;
            if (current >= target) {
                current = target;
                clearInterval(timer);
            }
            element.textContent = Math.floor(current);
        }, 16);
    }
    
    // Stats animation
    animateStats() {
        const statNumbers = document.querySelectorAll('.stat-number');
        // const targets = [90, 11, 24]; // 90%, 75%, 24/7
        
        statNumbers.forEach((stat, index) => {
            if (targets[index] !== undefined) {
                this.animateCounter(stat, targets[index]);
            }
        });
    }
}

// CSS for typing indicator animation
const typingCSS = `
.typing-dots {
    display: flex;
    gap: 4px;
    align-items: center;
}

.typing-dots span {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: #94a3b8;
    animation: typing 1.4s infinite ease-in-out;
}

.typing-dots span:nth-child(1) { animation-delay: 0s; }
.typing-dots span:nth-child(2) { animation-delay: 0.2s; }
.typing-dots span:nth-child(3) { animation-delay: 0.4s; }

@keyframes typing {
    0%, 60%, 100% {
        transform: translateY(0);
        opacity: 0.3;
    }
    30% {
        transform: translateY(-10px);
        opacity: 1;
    }
}

.status-toast {
    position: fixed;
    top: 100px;
    right: 20px;
    background: linear-gradient(135deg, #2563eb, #1d4ed8);
    color: white;
    padding: 16px 24px;
    border-radius: 12px;
    box-shadow: 0 8px 25px rgba(37, 99, 235, 0.3);
    z-index: 2000;
    transform: translateX(400px);
    transition: all 0.3s ease;
    font-weight: 500;
    max-width: 300px;
}
`;

// Add typing animation CSS
const style = document.createElement('style');
style.textContent = typingCSS;
document.head.appendChild(style);

// Initialize the application when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    const app = new DAgentUI();
    
    // Animate stats when they come into view
    const statsSection = document.querySelector('.stats-row');
    if (statsSection) {
        const statsObserver = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    app.animateStats();
                    statsObserver.disconnect();
                }
            });
        });
        statsObserver.observe(statsSection);
    }
    
    // Add smooth scrolling for anchor links
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            e.preventDefault();
            const target = document.querySelector(this.getAttribute('href'));
            if (target) {
                target.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });
    
    // Add header scroll effect
    const header = document.querySelector('.header');
    if (header) {
        window.addEventListener('scroll', () => {
            if (window.scrollY > 100) {
                header.style.background = 'rgba(255, 255, 255, 0.98)';
                header.style.boxShadow = '0 2px 20px rgba(0, 0, 0, 0.1)';
            } else {
                header.style.background = 'rgba(255, 255, 255, 0.95)';
                header.style.boxShadow = 'none';
            }
        });
    }
});

// Enhanced interaction features
class InteractionEnhancer {
    constructor() {
        this.setupAdvancedFeatures();
    }
    
    setupAdvancedFeatures() {
        this.addParticleBackground();
        this.setupParallaxEffect();
        this.addMorphingEffects();
    }
    
    addParticleBackground() {
        // Create subtle particle effect for hero section
        const hero = document.querySelector('.hero');
        if (!hero) return;
        
        const canvas = document.createElement('canvas');
        canvas.style.cssText = `
            position: absolute;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            pointer-events: none;
            opacity: 0.1;
        `;
        hero.style.position = 'relative';
        hero.appendChild(canvas);
        
        const ctx = canvas.getContext('2d');
        let particles = [];
        
        const resizeCanvas = () => {
            canvas.width = hero.offsetWidth;
            canvas.height = hero.offsetHeight;
        };
        
        const createParticles = () => {
            for (let i = 0; i < 50; i++) {
                particles.push({
                    x: Math.random() * canvas.width,
                    y: Math.random() * canvas.height,
                    size: Math.random() * 3 + 1,
                    speedX: (Math.random() - 0.5) * 0.5,
                    speedY: (Math.random() - 0.5) * 0.5
                });
            }
        };
        
        const animate = () => {
            ctx.clearRect(0, 0, canvas.width, canvas.height);
            ctx.fillStyle = 'white';
            
            particles.forEach(particle => {
                particle.x += particle.speedX;
                particle.y += particle.speedY;
                
                if (particle.x < 0 || particle.x > canvas.width) particle.speedX *= -1;
                if (particle.y < 0 || particle.y > canvas.height) particle.speedY *= -1;
                
                ctx.beginPath();
                ctx.arc(particle.x, particle.y, particle.size, 0, Math.PI * 2);
                ctx.fill();
            });
            
            requestAnimationFrame(animate);
        };
        
        resizeCanvas();
        createParticles();
        animate();
        
        window.addEventListener('resize', resizeCanvas);
    }
    
    setupParallaxEffect() {
        const parallaxElements = document.querySelectorAll('.hero, .features, .architecture');
        
        window.addEventListener('scroll', () => {
            const scrolled = window.pageYOffset;
            const rate = scrolled * -0.2;
            
            parallaxElements.forEach((element, index) => {
                const offset = rate * (index + 1);
                element.style.transform = `translateY(${offset}px)`;
            });
        });
    }
    
    addMorphingEffects() {
        const morphElements = document.querySelectorAll('.feature-icon');
        
        morphElements.forEach(element => {
            element.addEventListener('mouseenter', () => {
                element.style.borderRadius = '50%';
                element.style.transform = 'rotate(15deg) scale(1.1)';
            });
            
            element.addEventListener('mouseleave', () => {
                element.style.borderRadius = '12px';
                element.style.transform = 'rotate(0deg) scale(1)';
            });
        });
    }
}

// Initialize enhanced interactions
document.addEventListener('DOMContentLoaded', () => {
    new InteractionEnhancer();
});