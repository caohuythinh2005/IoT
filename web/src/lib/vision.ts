import type { DetectedObject, ObjectDetection } from "@tensorflow-models/coco-ssd";

let model: Promise<ObjectDetection> | null = null;

/** Loads TensorFlow.js and COCO-SSD on first use only, so they stay out of the main bundle.
 *  The model weights (~5 MB) are downloaded by the browser once and then cached. */
export function loadDetector(): Promise<ObjectDetection> {
  model ??= (async () => {
    const tf = await import("@tensorflow/tfjs");
    await tf.ready();
    const coco = await import("@tensorflow-models/coco-ssd");
    return coco.load({ base: "lite_mobilenet_v2" });
  })().catch((error: unknown) => {
    model = null; // allow a retry after a network failure
    throw error;
  });
  return model;
}

/** Objects in the image, most confident first. Runs entirely in the browser. */
export async function detectObjects(source: HTMLImageElement | HTMLVideoElement | HTMLCanvasElement):
  Promise<DetectedObject[]> {
  const detector = await loadDetector();
  const found = await detector.detect(source, 6, 0.35);
  return found.sort((a, b) => b.score - a.score);
}

export type { DetectedObject };
