import { useEffect, useRef } from 'react';

interface BirdEntity {
  x: number;
  yFrac: number;
  scale: number;
  speed: number;
  flapSpeed: number;
  phase: number;
  swayAmp: number;
  color: string;
  alpha: number;
}

interface FireflyMote {
  xFrac: number;
  yFrac: number;
  radius: number;
  riseSpeed: number;
  swayFreq: number;
  phase: number;
  color: string;
  alpha: number;
}

interface LeafParticle {
  xFrac: number;
  yFrac: number;
  size: number;
  vx: number;
  vy: number;
  rot: number;
  rotSpeed: number;
  phase: number;
  color: string;
  alpha: number;
}

/**
 * Full-viewport HTML5 Canvas wildlife & botanical background animation for BIRD VISION AI.
 * Renders drifting canopy aurora glows, layered rolling hills, wing-flapping birds,
 * glowing forest pollen motes, and drifting botanical leaves behind frosted foreground cards.
 */
export default function AmbientBackground() {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const prefersReduced =
      typeof window !== 'undefined' &&
      window.matchMedia &&
      window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    let width = window.innerWidth;
    let height = window.innerHeight;
    let rafId = 0;

    const resize = () => {
      const dpr = Math.min(window.devicePixelRatio || 1, 1.5);
      width = window.innerWidth;
      height = window.innerHeight;
      canvas.width = Math.floor(width * dpr);
      canvas.height = Math.floor(height * dpr);
      canvas.style.width = `${width}px`;
      canvas.style.height = `${height}px`;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    };

    resize();
    window.addEventListener('resize', resize);

    // Pre-seed flocks at staggered initial horizontal positions so birds are immediately visible
    const birds: BirdEntity[] = [
      // Upper V-formation (visible right behind translucent header & hero margins)
      { x: 0.14, yFrac: 0.08, scale: 1.05, speed: 0.042, flapSpeed: 4.8, phase: 0.2, swayAmp: 14, color: '#133E2B', alpha: 0.48 },
      { x: 0.09, yFrac: 0.105, scale: 0.82, speed: 0.042, flapSpeed: 5.1, phase: 1.1, swayAmp: 14, color: '#1B4332', alpha: 0.42 },
      { x: 0.19, yFrac: 0.115, scale: 0.76, speed: 0.042, flapSpeed: 5.3, phase: 2.0, swayAmp: 14, color: '#2D6A4F', alpha: 0.38 },
      // Mid-upper soaring duo
      { x: 0.68, yFrac: 0.22, scale: 1.15, speed: 0.032, flapSpeed: 4.2, phase: 0.8, swayAmp: 18, color: '#1B4332', alpha: 0.42 },
      { x: 0.62, yFrac: 0.25, scale: 0.86, speed: 0.032, flapSpeed: 4.5, phase: 2.2, swayAmp: 16, color: '#2D6A4F', alpha: 0.36 },
      // Mid-canvas gliders (shimmer cleanly behind frosted cards & gaps)
      { x: 0.34, yFrac: 0.46, scale: 0.96, speed: 0.038, flapSpeed: 4.9, phase: 1.5, swayAmp: 20, color: '#133E2B', alpha: 0.36 },
      { x: 0.86, yFrac: 0.52, scale: 1.22, speed: 0.028, flapSpeed: 3.9, phase: 2.9, swayAmp: 16, color: '#2D6A4F', alpha: 0.40 },
      { x: 0.28, yFrac: 0.49, scale: 0.72, speed: 0.038, flapSpeed: 5.4, phase: 0.4, swayAmp: 20, color: '#40916C', alpha: 0.32 },
      // Lower canopy flock above hills
      { x: 0.52, yFrac: 0.72, scale: 1.12, speed: 0.046, flapSpeed: 4.6, phase: 1.8, swayAmp: 14, color: '#133E2B', alpha: 0.46 },
      { x: 0.47, yFrac: 0.75, scale: 0.84, speed: 0.046, flapSpeed: 5.0, phase: 2.7, swayAmp: 14, color: '#2D6A4F', alpha: 0.40 },
      { x: 0.80, yFrac: 0.80, scale: 0.92, speed: 0.035, flapSpeed: 4.4, phase: 0.9, swayAmp: 12, color: '#1B4332', alpha: 0.38 },
    ];

    const motes: FireflyMote[] = Array.from({ length: 34 }, (_, idx) => ({
      xFrac: ((idx * 37) % 100) / 100,
      yFrac: ((idx * 61) % 100) / 100,
      radius: 2.4 + (idx % 4) * 1.4,
      riseSpeed: 0.014 + (idx % 5) * 0.004,
      swayFreq: 0.7 + (idx % 3) * 0.35,
      phase: idx * 0.85,
      color: idx % 3 === 0 ? '217, 179, 88' : idx % 2 === 0 ? '64, 145, 108' : '116, 198, 157',
      alpha: 0.45 + (idx % 3) * 0.14,
    }));

    const leaves: LeafParticle[] = Array.from({ length: 12 }, (_, idx) => ({
      xFrac: ((idx * 29 + 7) % 100) / 100,
      yFrac: ((idx * 43 + 11) % 100) / 100,
      size: 10 + (idx % 4) * 3.5,
      vx: 0.012 + (idx % 3) * 0.005,
      vy: 0.006 + (idx % 3) * 0.003,
      rot: idx * 0.7,
      rotSpeed: (idx % 2 === 0 ? 1 : -1) * (0.45 + (idx % 3) * 0.2),
      phase: idx * 1.1,
      color: idx % 2 === 0 ? '#40916C' : '#52B788',
      alpha: 0.34 + (idx % 3) * 0.08,
    }));

    const drawBird = (x: number, y: number, scale: number, wingBeat: number, color: string, alpha: number) => {
      ctx.save();
      ctx.translate(x, y);
      ctx.scale(scale, scale);
      ctx.globalAlpha = alpha;
      ctx.strokeStyle = color;
      ctx.fillStyle = color;
      ctx.lineCap = 'round';
      ctx.lineJoin = 'round';

      const wingLift = -wingBeat * 11;
      const tipDroop = -wingBeat * 4;

      // Graceful avian silhouette with curved flapping wings
      ctx.beginPath();
      ctx.moveTo(-22, tipDroop);
      ctx.quadraticCurveTo(-11, wingLift - 5, 0, -1);
      ctx.quadraticCurveTo(11, wingLift - 5, 22, tipDroop);
      ctx.quadraticCurveTo(12, wingLift + 1, 0, 3.2);
      ctx.quadraticCurveTo(-12, wingLift + 1, -22, tipDroop);
      ctx.closePath();
      ctx.fill();

      ctx.restore();
    };

    const drawLeaf = (x: number, y: number, size: number, angle: number, color: string, alpha: number) => {
      ctx.save();
      ctx.translate(x, y);
      ctx.rotate(angle);
      ctx.globalAlpha = alpha;
      ctx.fillStyle = color;

      ctx.beginPath();
      ctx.moveTo(0, -size);
      ctx.quadraticCurveTo(size * 0.75, -size * 0.2, 0, size);
      ctx.quadraticCurveTo(-size * 0.75, -size * 0.2, 0, -size);
      ctx.closePath();
      ctx.fill();

      ctx.strokeStyle = '#133E2B';
      ctx.globalAlpha = alpha * 0.55;
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(0, -size * 0.75);
      ctx.lineTo(0, size * 0.8);
      ctx.stroke();

      ctx.restore();
    };

    const drawHill = (
      t: number,
      baseYFrac: number,
      amp1: number,
      amp2: number,
      speed1: number,
      speed2: number,
      color: string,
    ) => {
      ctx.save();
      ctx.fillStyle = color;
      ctx.beginPath();
      const baseY = height * baseYFrac;
      ctx.moveTo(0, height);
      const step = Math.max(24, Math.floor(width / 44));
      for (let x = 0; x <= width + step; x += step) {
        const nx = x / Math.max(width, 1);
        const y =
          baseY +
          Math.sin(nx * Math.PI * 2.4 + t * speed1) * amp1 +
          Math.cos(nx * Math.PI * 4.1 - t * speed2) * amp2;
        ctx.lineTo(x, y);
      }
      ctx.lineTo(width, height);
      ctx.closePath();
      ctx.fill();
      ctx.restore();
    };

    const startTime = performance.now();

    const renderFrame = (now: number) => {
      const t = (now - startTime) * 0.001;

      // 1. Warm cream-to-sage living sky wash
      const skyGrad = ctx.createLinearGradient(0, 0, width * 0.4, height);
      skyGrad.addColorStop(0, '#FAF7F0');
      skyGrad.addColorStop(0.55, '#F2F7F2');
      skyGrad.addColorStop(1, '#E4F1E8');
      ctx.fillStyle = skyGrad;
      ctx.fillRect(0, 0, width, height);

      // 2. Drifting radial emerald & sunlit aura glows
      const glows = [
        {
          cx: width * (0.2 + 0.14 * Math.sin(t * 0.24)),
          cy: height * (0.18 + 0.1 * Math.cos(t * 0.19)),
          r: Math.max(width, height) * 0.38,
          c0: 'rgba(116, 198, 157, 0.34)',
          c1: 'rgba(116, 198, 157, 0)',
        },
        {
          cx: width * (0.82 + 0.12 * Math.cos(t * 0.21)),
          cy: height * (0.34 + 0.12 * Math.sin(t * 0.25)),
          r: Math.max(width, height) * 0.42,
          c0: 'rgba(64, 145, 108, 0.22)',
          c1: 'rgba(64, 145, 108, 0)',
        },
        {
          cx: width * (0.48 + 0.18 * Math.sin(t * 0.17 + 1.4)),
          cy: height * (0.76 + 0.09 * Math.cos(t * 0.22)),
          r: Math.max(width, height) * 0.44,
          c0: 'rgba(149, 213, 178, 0.36)',
          c1: 'rgba(149, 213, 178, 0)',
        },
        {
          cx: width * (0.72 + 0.15 * Math.cos(t * 0.28 + 2.1)),
          cy: height * (0.15 + 0.08 * Math.sin(t * 0.23)),
          r: Math.max(width, height) * 0.28,
          c0: 'rgba(233, 196, 106, 0.20)',
          c1: 'rgba(233, 196, 106, 0)',
        },
      ];

      for (const g of glows) {
        const rg = ctx.createRadialGradient(g.cx, g.cy, 0, g.cx, g.cy, g.r);
        rg.addColorStop(0, g.c0);
        rg.addColorStop(1, g.c1);
        ctx.fillStyle = rg;
        ctx.fillRect(0, 0, width, height);
      }

      // 3. Layered undulating forest canopy horizon waves along bottom
      drawHill(t, 0.81, 26, 14, 0.32, 0.21, 'rgba(149, 213, 178, 0.32)');
      drawHill(t + 4, 0.87, 22, 12, -0.26, 0.31, 'rgba(82, 183, 136, 0.28)');
      drawHill(t + 9, 0.93, 18, 10, 0.38, -0.24, 'rgba(27, 67, 50, 0.22)');

      // 4. Drifting botanical leaves
      for (const leaf of leaves) {
        const lx = ((leaf.xFrac + t * leaf.vx) % 1.12 - 0.06) * width;
        const ly = ((leaf.yFrac + t * leaf.vy + 0.03 * Math.sin(t * 0.9 + leaf.phase)) % 1.12 - 0.06) * height;
        const angle = leaf.rot + t * leaf.rotSpeed;
        drawLeaf(lx, ly, leaf.size, angle, leaf.color, leaf.alpha);
      }

      // 5. Rising sunlit pollen / firefly bokeh motes
      for (const mote of motes) {
        const mx =
          ((mote.xFrac + 0.025 * Math.sin(t * mote.swayFreq + mote.phase) + 1) % 1) * width;
        const my =
          ((mote.yFrac - t * mote.riseSpeed + 100) % 1.08 - 0.04) * height;
        const pulse = 0.65 + 0.35 * Math.sin(t * 2.2 + mote.phase);
        const rOuter = mote.radius * 3.4;
        const mg = ctx.createRadialGradient(mx, my, 0, mx, my, rOuter);
        mg.addColorStop(0, `rgba(${mote.color}, ${(mote.alpha * pulse).toFixed(3)})`);
        mg.addColorStop(0.45, `rgba(${mote.color}, ${(mote.alpha * 0.42 * pulse).toFixed(3)})`);
        mg.addColorStop(1, `rgba(${mote.color}, 0)`);
        ctx.fillStyle = mg;
        ctx.beginPath();
        ctx.arc(mx, my, rOuter, 0, Math.PI * 2);
        ctx.fill();
      }

      // 6. Wing-flapping gliding birds across upper, mid, and lower sky
      for (const b of birds) {
        const progress = (b.x + t * b.speed) % 1.16;
        const bx = (progress - 0.08) * width;
        const by = b.yFrac * height + Math.sin(t * 1.1 + b.phase) * b.swayAmp;
        const wingBeat = Math.sin(t * b.flapSpeed + b.phase);
        drawBird(bx, by, b.scale, wingBeat, b.color, b.alpha);
      }

      if (!prefersReduced) {
        rafId = window.requestAnimationFrame(renderFrame);
      }
    };

    renderFrame(startTime);

    return () => {
      window.removeEventListener('resize', resize);
      if (rafId) {
        window.cancelAnimationFrame(rafId);
      }
    };
  }, []);

  return (
    <div
      aria-hidden="true"
      className="bv-ambient-canvas pointer-events-none fixed inset-0 z-0 overflow-hidden select-none"
    >
      <canvas ref={canvasRef} className="block h-full w-full" />
    </div>
  );
}
