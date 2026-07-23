/**
 * KELP Landing Page - "Bold Deal Flow" Engine
 * -------------------------------------------
 * - Directional flow (Pipeline metaphor)
 * - "Hub" nodes (Major corporations)
 * - Magnetic mouse interaction
 * - Dynamic "Acquisition" pulsing
 */

document.addEventListener('DOMContentLoaded', () => {
    // initBoldCanvas(); // Moved to ma-animation.js
    initTypewriter();
});

function initBoldCanvas() {
    const canvas = document.getElementById('ma-network');
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    let width, height;
    let particles = [];

    // Configuration - BOLDER settings
    const config = {
        particleCount: 120, // More dense
        connectionRadius: 180,
        flowSpeed: 0.8, // Faster flow
        colors: ['#8b5cf6', '#ec4899', '#f97316', '#06b6d4', '#ffffff'],
        hubChance: 0.05 // 5% chance to be a "Major Hub"
    };

    // Resize handler
    function resize() {
        width = window.innerWidth;
        height = window.innerHeight;
        canvas.width = width;
        canvas.height = height;
    }

    window.addEventListener('resize', resize);
    resize();

    // Mouse Interaction
    const mouse = { x: null, y: null, radius: 250 };
    window.addEventListener('mousemove', (e) => {
        mouse.x = e.x;
        mouse.y = e.y;
    });

    // Particle Class
    class Particle {
        constructor() {
            this.init(Math.random() * width, Math.random() * height);
        }

        init(x, y) {
            this.x = x;
            this.y = y;
            this.isHub = Math.random() < config.hubChance;

            // Hubs are bigger, slower, and brighter
            this.size = this.isHub ? Math.random() * 4 + 3 : Math.random() * 2 + 1;
            this.baseX = this.x;
            this.baseY = this.y;

            // Flow direction (generally rightwards + slight vertical noise)
            this.vx = (Math.random() * 0.5 + 0.2) * config.flowSpeed;
            this.vy = (Math.random() - 0.5) * 0.5;

            this.color = this.isHub ? '#FFD700' : config.colors[Math.floor(Math.random() * config.colors.length)];
            this.pulse = 0;
        }

        update() {
            // Move
            this.x += this.vx;
            this.y += this.vy;

            // Pulse effect for hubs
            if (this.isHub) {
                this.pulse += 0.05;
                this.size += Math.sin(this.pulse) * 0.05;
            }

            // Mouse Interaction (Magnetism)
            if (mouse.x != null) {
                let dx = mouse.x - this.x;
                let dy = mouse.y - this.y;
                let distance = Math.sqrt(dx * dx + dy * dy);

                if (distance < mouse.radius) {
                    const forceDirectionX = dx / distance;
                    const forceDirectionY = dy / distance;
                    const force = (mouse.radius - distance) / mouse.radius;
                    // Attraction force
                    const directionX = forceDirectionX * force * 3;
                    const directionY = forceDirectionY * force * 3;
                    this.x += directionX;
                    this.y += directionY;
                }
            }

            // Wrap around screen (Pipeline flow)
            if (this.x > width + 50) this.x = -50;
            if (this.x < -50) this.x = width + 50;
            if (this.y > height + 50) this.y = -50;
            if (this.y < -50) this.y = height + 50;
        }

        draw() {
            ctx.beginPath();
            ctx.arc(this.x, this.y, this.size, 0, Math.PI * 2);
            ctx.fillStyle = this.color;
            ctx.fill();

            // Hub glow
            if (this.isHub) {
                ctx.shadowBlur = 20;
                ctx.shadowColor = this.color;
            } else {
                ctx.shadowBlur = 5;
                ctx.shadowColor = this.color;
            }
            ctx.shadowBlur = 0; // Reset for lines
        }
    }

    // Initialize
    for (let i = 0; i < config.particleCount; i++) {
        particles.push(new Particle());
    }

    // Animation Loop
    function animate() {
        ctx.clearRect(0, 0, width, height);

        particles.forEach(p => {
            p.update();
            p.draw();
        });

        // Bold Connections
        connectParticles();

        requestAnimationFrame(animate);
    }

    function connectParticles() {
        let opacity = 1;
        for (let a = 0; a < particles.length; a++) {
            for (let b = a; b < particles.length; b++) {
                let dx = particles[a].x - particles[b].x;
                let dy = particles[a].y - particles[b].y;
                let distance = Math.sqrt(dx * dx + dy * dy);

                if (distance < config.connectionRadius) {
                    opacity = 1 - (distance / config.connectionRadius);

                    ctx.beginPath();
                    ctx.strokeStyle = `rgba(139, 92, 246, ${opacity * 0.4})`; // Brighter/Bolder lines
                    ctx.lineWidth = 1;

                    // If Hub connection, make it gold and thicker
                    if (particles[a].isHub || particles[b].isHub) {
                        ctx.strokeStyle = `rgba(255, 215, 0, ${opacity * 0.5})`;
                        ctx.lineWidth = 1.5;
                    }

                    ctx.moveTo(particles[a].x, particles[a].y);
                    ctx.lineTo(particles[b].x, particles[b].y);
                    ctx.stroke();
                }
            }
        }
    }

    animate();
}

function initTypewriter() {
    const el = document.getElementById('typewriter-text');
    if (!el) return;

    // More aggressive/tech text
    const lines = [
        "> INITIATING DEAL FLOW PROTOCOL...",
        "> ACCESSING SECURE DATA ROOMS [ENCRYPTED]",
        "> JANUS AI: ANALYZING 4,500 DOCUMENTS...",
        "> IDENTIFYING SYNERGIES...",
        "> READY. PIPELINE ACTIVE."
    ];

    let lineIndex = 0;
    let charIndex = 0;

    function type() {
        if (lineIndex < lines.length) {
            if (charIndex < lines[lineIndex].length) {
                let currentLineDiv = el.lastElementChild;
                if (!currentLineDiv || charIndex === 0) {
                    currentLineDiv = document.createElement('div');
                    currentLineDiv.className = 'term-line';
                    currentLineDiv.style.marginBottom = '4px';
                    // Color coding
                    if (lines[lineIndex].includes('READY')) {
                        currentLineDiv.style.color = '#27ca40';
                        currentLineDiv.style.fontWeight = 'bold';
                    }
                    el.appendChild(currentLineDiv);
                }

                currentLineDiv.textContent += lines[lineIndex].charAt(charIndex);
                charIndex++;
                setTimeout(type, 15); // Faster typing
            } else {
                lineIndex++;
                charIndex = 0;
                setTimeout(type, 300); // Shorter pause
            }
        }
    }

    el.innerHTML = ''; // Clear prev
    type();
}
