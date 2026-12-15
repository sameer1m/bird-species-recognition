import { useEffect, useRef, useState, type PointerEvent as ReactPointerEvent } from 'react';
import { Check, Crop, RotateCcw, X } from 'lucide-react';

interface CropBox {
  x: number; // 0..1 relative to rendered image width
  y: number; // 0..1 relative to rendered image height
  w: number;
  h: number;
}

interface Props {
  filename: string;
  imageUrl: string;
  onCancel: () => void;
  onApply: (croppedFile: File, previewUrl: string, dimensionsLabel: string) => void;
}

type DragMode = 'move' | 'nw' | 'ne' | 'sw' | 'se' | null;

const MIN_CROP = 0.12;

export default function ImageCropModal({ filename, imageUrl, onCancel, onApply }: Props) {
  const imgRef = useRef<HTMLImageElement | null>(null);
  const containerRef = useRef<HTMLDivElement | null>(null);
  const previewCanvasRef = useRef<HTMLCanvasElement | null>(null);

  const [naturalSize, setNaturalSize] = useState<{ w: number; h: number }>({ w: 0, h: 0 });
  const [crop, setCrop] = useState<CropBox>({ x: 0.08, y: 0.08, w: 0.84, h: 0.84 });
  const [dragMode, setDragMode] = useState<DragMode>(null);
  const dragStartRef = useRef<{ clientX: number; clientY: number; startCrop: CropBox }>({
    clientX: 0,
    clientY: 0,
    startCrop: { x: 0.08, y: 0.08, w: 0.84, h: 0.84 },
  });

  // Update live preview canvas whenever crop box or image loads
  useEffect(() => {
    const img = imgRef.current;
    const canvas = previewCanvasRef.current;
    if (!img || !canvas || !naturalSize.w || !naturalSize.h) return;

    const sx = Math.max(0, Math.round(crop.x * naturalSize.w));
    const sy = Math.max(0, Math.round(crop.y * naturalSize.h));
    const sw = Math.max(16, Math.round(crop.w * naturalSize.w));
    const sh = Math.max(16, Math.round(crop.h * naturalSize.h));

    const maxPreview = 220;
    const scale = Math.min(maxPreview / sw, maxPreview / sh);
    canvas.width = Math.max(1, Math.round(sw * scale));
    canvas.height = Math.max(1, Math.round(sh * scale));

    const ctx = canvas.getContext('2d');
    if (ctx) {
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      ctx.drawImage(img, sx, sy, sw, sh, 0, 0, canvas.width, canvas.height);
    }
  }, [crop, naturalSize]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onCancel();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [onCancel]);

  const startDrag = (mode: DragMode, e: ReactPointerEvent) => {
    e.preventDefault();
    e.stopPropagation();
    (e.currentTarget as HTMLElement).setPointerCapture(e.pointerId);
    dragStartRef.current = {
      clientX: e.clientX,
      clientY: e.clientY,
      startCrop: { ...crop },
    };
    setDragMode(mode);
  };

  const handlePointerMove = (e: ReactPointerEvent) => {
    if (!dragMode || !containerRef.current) return;
    const rect = containerRef.current.getBoundingClientRect();
    if (rect.width <= 0 || rect.height <= 0) return;

    const dx = (e.clientX - dragStartRef.current.clientX) / rect.width;
    const dy = (e.clientY - dragStartRef.current.clientY) / rect.height;
    const s = dragStartRef.current.startCrop;

    if (dragMode === 'move') {
      const nx = Math.min(Math.max(0, s.x + dx), 1 - s.w);
      const ny = Math.min(Math.max(0, s.y + dy), 1 - s.h);
      setCrop({ ...s, x: nx, y: ny });
      return;
    }

    let left = s.x;
    let top = s.y;
    let right = s.x + s.w;
    let bottom = s.y + s.h;

    if (dragMode === 'nw' || dragMode === 'sw') {
      left = Math.min(Math.max(0, s.x + dx), right - MIN_CROP);
    }
    if (dragMode === 'ne' || dragMode === 'se') {
      right = Math.max(Math.min(1, right + dx), left + MIN_CROP);
    }
    if (dragMode === 'nw' || dragMode === 'ne') {
      top = Math.min(Math.max(0, s.y + dy), bottom - MIN_CROP);
    }
    if (dragMode === 'sw' || dragMode === 'se') {
      bottom = Math.max(Math.min(1, bottom + dy), top + MIN_CROP);
    }

    setCrop({
      x: left,
      y: top,
      w: Math.max(MIN_CROP, right - left),
      h: Math.max(MIN_CROP, bottom - top),
    });
  };

  const endDrag = () => {
    setDragMode(null);
  };

  const applyPreset = (margin: number) => {
    setCrop({
      x: margin,
      y: margin,
      w: 1 - 2 * margin,
      h: 1 - 2 * margin,
    });
  };

  const handleConfirm = () => {
    const img = imgRef.current;
    if (!img || !naturalSize.w || !naturalSize.h) return;

    const sx = Math.max(0, Math.round(crop.x * naturalSize.w));
    const sy = Math.max(0, Math.round(crop.y * naturalSize.h));
    const sw = Math.max(32, Math.min(naturalSize.w - sx, Math.round(crop.w * naturalSize.w)));
    const sh = Math.max(32, Math.min(naturalSize.h - sy, Math.round(crop.h * naturalSize.h)));

    const offscreen = document.createElement('canvas');
    offscreen.width = sw;
    offscreen.height = sh;
    const ctx = offscreen.getContext('2d');
    if (!ctx) return;

    ctx.drawImage(img, sx, sy, sw, sh, 0, 0, sw, sh);
    offscreen.toBlob(
      (blob) => {
        if (!blob) return;
        const base = filename.replace(/\.[^.]+$/, '');
        const croppedFile = new File([blob], `${base}_cropped.jpg`, {
          type: 'image/jpeg',
          lastModified: Date.now(),
        });
        const url = URL.createObjectURL(blob);
        onApply(croppedFile, url, `${sw} x ${sh} px`);
      },
      'image/jpeg',
      0.94,
    );
  };

  const outW = naturalSize.w ? Math.round(crop.w * naturalSize.w) : 0;
  const outH = naturalSize.h ? Math.round(crop.h * naturalSize.h) : 0;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4 backdrop-blur-xs"
      onClick={onCancel}
    >
      <div
        className="max-h-[92vh] w-full max-w-4xl overflow-y-auto rounded-3xl border border-[#DCE6DF] bg-white shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between border-b border-[#DCE6DF] bg-[#133E2B] px-6 py-4 text-white">
          <div className="flex items-center gap-2">
            <Crop className="h-5 w-5 text-[#95D5B2]" />
            <div>
              <h3 className="text-base font-bold">Crop &amp; Focus on the Bird</h3>
              <p className="text-xs text-[#D8F3DC]">Drag the green frame or corners around the bird before identification.</p>
            </div>
          </div>
          <button
            onClick={onCancel}
            aria-label="Close crop tool"
            className="rounded-lg bg-white/10 p-1.5 text-white hover:bg-white/20"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="grid gap-6 p-6 md:grid-cols-12">
          {/* Interactive Crop Area */}
          <div className="flex flex-col items-center justify-center rounded-2xl border border-[#DCE6DF] bg-[#1A2420] p-4 md:col-span-8">
            <div
              ref={containerRef}
              className="relative inline-block max-h-[60vh] select-none touch-none overflow-hidden"
              onPointerMove={handlePointerMove}
              onPointerUp={endDrag}
              onPointerCancel={endDrag}
            >
              <img
                ref={imgRef}
                src={imageUrl}
                alt={filename}
                draggable={false}
                onLoad={(e) => {
                  const im = e.currentTarget;
                  setNaturalSize({ w: im.naturalWidth, h: im.naturalHeight });
                }}
                className="block max-h-[58vh] max-w-full object-contain"
              />

              {/* Dimmed Overlay Bands outside crop */}
              <div
                className="pointer-events-none absolute inset-x-0 top-0 bg-black/55"
                style={{ height: `${crop.y * 100}%` }}
              />
              <div
                className="pointer-events-none absolute inset-x-0 bottom-0 bg-black/55"
                style={{ height: `${(1 - crop.y - crop.h) * 100}%` }}
              />
              <div
                className="pointer-events-none absolute left-0 bg-black/55"
                style={{
                  top: `${crop.y * 100}%`,
                  height: `${crop.h * 100}%`,
                  width: `${crop.x * 100}%`,
                }}
              />
              <div
                className="pointer-events-none absolute right-0 bg-black/55"
                style={{
                  top: `${crop.y * 100}%`,
                  height: `${crop.h * 100}%`,
                  width: `${(1 - crop.x - crop.w) * 100}%`,
                }}
              />

              {/* Draggable Crop Box */}
              <div
                onPointerDown={(e) => startDrag('move', e)}
                className="absolute cursor-move border-2 border-[#74C69D] shadow-[0_0_0_1px_rgba(0,0,0,0.4)]"
                style={{
                  left: `${crop.x * 100}%`,
                  top: `${crop.y * 100}%`,
                  width: `${crop.w * 100}%`,
                  height: `${crop.h * 100}%`,
                }}
              >
                {/* Corner Handles */}
                <span
                  onPointerDown={(e) => startDrag('nw', e)}
                  className="absolute -left-2 -top-2 h-4 w-4 cursor-nwse-resize rounded-sm border border-[#133E2B] bg-white shadow"
                />
                <span
                  onPointerDown={(e) => startDrag('ne', e)}
                  className="absolute -right-2 -top-2 h-4 w-4 cursor-nesw-resize rounded-sm border border-[#133E2B] bg-white shadow"
                />
                <span
                  onPointerDown={(e) => startDrag('sw', e)}
                  className="absolute -bottom-2 -left-2 h-4 w-4 cursor-nesw-resize rounded-sm border border-[#133E2B] bg-white shadow"
                />
                <span
                  onPointerDown={(e) => startDrag('se', e)}
                  className="absolute -bottom-2 -right-2 h-4 w-4 cursor-nwse-resize rounded-sm border border-[#133E2B] bg-white shadow"
                />
              </div>
            </div>

            <div className="mt-3 flex flex-wrap gap-2">
              <button
                type="button"
                onClick={() => applyPreset(0)}
                className="rounded-lg bg-white/10 px-2.5 py-1 text-xs font-semibold text-white hover:bg-white/20"
              >
                Full Image
              </button>
              <button
                type="button"
                onClick={() => applyPreset(0.1)}
                className="rounded-lg bg-white/10 px-2.5 py-1 text-xs font-semibold text-white hover:bg-white/20"
              >
                Center 80%
              </button>
              <button
                type="button"
                onClick={() => applyPreset(0.2)}
                className="rounded-lg bg-white/10 px-2.5 py-1 text-xs font-semibold text-white hover:bg-white/20"
              >
                Center 60%
              </button>
            </div>
          </div>

          {/* Right Live Preview & Actions */}
          <div className="flex flex-col justify-between space-y-4 md:col-span-4">
            <div className="rounded-2xl border border-[#DCE6DF] bg-[#FAF7F0] p-4">
              <div className="text-xs font-bold uppercase tracking-wider text-[#40916C]">Cropped Bird Preview</div>
              <div className="mt-3 flex min-h-[180px] items-center justify-center rounded-xl border border-[#DCE6DF] bg-white p-2">
                <canvas ref={previewCanvasRef} className="max-h-48 max-w-full rounded-lg" />
              </div>
              <div className="mt-3 space-y-1 text-xs text-[#4B5E54]">
                <div className="truncate font-semibold text-[#133E2B]">{filename}</div>
                <div className="font-mono-num">
                  Selection: {outW} &times; {outH} px
                </div>
              </div>
            </div>

            <div className="space-y-2.5">
              <button
                type="button"
                onClick={handleConfirm}
                className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-[#133E2B] px-4 py-3 text-sm font-bold text-white shadow-sm hover:bg-[#1B4332]"
              >
                <Check className="h-4 w-4" />
                Save Crop &amp; Preview
              </button>
              <button
                type="button"
                onClick={() => applyPreset(0.08)}
                className="inline-flex w-full items-center justify-center gap-2 rounded-xl border border-[#DCE6DF] bg-[#FAF7F0] px-4 py-2 text-xs font-semibold text-[#133E2B] hover:bg-[#EAF4EE]"
              >
                <RotateCcw className="h-3.5 w-3.5" />
                Reset Selection
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
