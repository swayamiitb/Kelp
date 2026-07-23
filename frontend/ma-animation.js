/**
 * KELP - "Vibrant Deal Flow" Universal Background Engine
 * ----------------------------------------------------
 * Shared animation for Landing Page and Main App.
 * - High Vibrancy: Neon colors, strong connections.
 * - Directional Flow: Representing active deal pipeline.
 * - Interactive: Strong mouse repulsion/magnetism.
 */

document.addEventListener('DOMContentLoaded', () => {
    initVibrantCanvas();
});

function initVibrantCanvas() {
    // Create canvas if it doesn't exist (e.g. in index.html where we might inject it)
    let canvas = document.getElementById('ma-network');
    if (!canvas) {
        // If not found, try to find the bg-div to replace or append to body
        canvas = document.createElement('canvas');
        canvas.id = 'ma-network';
        canvas.style.position = 'fixed';
        canvas.style.top = '0';
        canvas.style.left = '0';
        canvas.style.width = '100%';
        canvas.style.height = '100%';
        canvas.style.zIndex = '-1';
        canvas.style.opacity = '1'; // Full opacity for vibrancy
        document.body.prepend(canvas);
    }

    const ctx = canvas.getContext('2d');
    let width, height;
    let particles = [];

    // VIBRANT Configuration
    const config = {
        particleCount: 250, // Denser network (Requested boost)
        connectionRadius: 200,
        flowSpeed: 1.0,
        colors: [
            '#a78bfa', // Bright Violet
            '#f472b6', // Pink
            '#fb923c', // Orange
            '#22d3ee', // Cyan
            '#ffffff'  // White accents
        ],
        hubChance: 0.08 // More hubs
    };

    function resize() {
        width = window.innerWidth;
        height = window.innerHeight;
        canvas.width = width;
        canvas.height = height;
    }

    window.addEventListener('resize', resize);
    resize();

    const mouse = { x: null, y: null, radius: 300 };
    window.addEventListener('mousemove', (e) => {
        mouse.x = e.x;
        mouse.y = e.y;
    });

    class Particle {
        constructor() {
            this.init(Math.random() * width, Math.random() * height);
        }

        init(x, y) {
            this.x = x;
            this.y = y;
            this.isHub = Math.random() < config.hubChance;

            this.size = this.isHub ? Math.random() * 5 + 4 : Math.random() * 3 + 2; // Bigger particles

            this.vx = (Math.random() * 0.5 + 0.3) * config.flowSpeed;
            this.vy = (Math.random() - 0.5) * 0.6;

            this.color = this.isHub ? '#FFD700' : config.colors[Math.floor(Math.random() * config.colors.length)];
            this.pulse = Math.random() * Math.PI;
        }

        update() {
            this.x += this.vx;
            this.y += this.vy;

            if (this.isHub) {
                this.pulse += 0.05;
                this.size += Math.sin(this.pulse) * 0.1;
            }

            // Mouse Magnetism
            if (mouse.x != null) {
                let dx = mouse.x - this.x;
                let dy = mouse.y - this.y;
                let distance = Math.sqrt(dx * dx + dy * dy);

                if (distance < mouse.radius) {
                    const force = (mouse.radius - distance) / mouse.radius;
                    const directionX = (dx / distance) * force * 5;
                    const directionY = (dy / distance) * force * 5;
                    this.x += directionX;
                    this.y += directionY;
                }
            }

            // Wrap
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

            // Strong Glow
            ctx.shadowBlur = this.isHub ? 30 : 10;
            ctx.shadowColor = this.color;
            ctx.shadowBlur = 0;
        }
    }

    for (let i = 0; i < config.particleCount; i++) {
        particles.push(new Particle());
    }

    function animate() {
        ctx.clearRect(0, 0, width, height);

        // Draw connections first (behind particles)
        connectParticles();

        particles.forEach(p => {
            p.update();
            p.draw();
        });

        requestAnimationFrame(animate);
    }

    function connectParticles() {
        for (let a = 0; a < particles.length; a++) {
            for (let b = a; b < particles.length; b++) {
                let dx = particles[a].x - particles[b].x;
                let dy = particles[a].y - particles[b].y;
                let distance = Math.sqrt(dx * dx + dy * dy);

                if (distance < config.connectionRadius) {
                    // Stronger opacity curve
                    let opacity = 1 - (distance / config.connectionRadius);
                    opacity = opacity * opacity; // Non-linear fade

                    ctx.beginPath();
                    ctx.lineWidth = 1.5;

                    if (particles[a].isHub || particles[b].isHub) {
                        ctx.strokeStyle = `rgba(255, 215, 0, ${opacity * 0.8})`; // Gold, high opacity
                        ctx.lineWidth = 2;
                    } else {
                        ctx.strokeStyle = `rgba(167, 139, 250, ${opacity * 0.6})`; // Violet, good opacity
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
