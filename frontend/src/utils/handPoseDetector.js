import { FilesetResolver, HandLandmarker } from '@mediapipe/tasks-vision';

let detectorPromise;
let detectorUsers = 0;
let disposalTimer;

async function createDetector() {
  const fileset = await FilesetResolver.forVisionTasks(
    `${import.meta.env.BASE_URL}mediapipe/wasm`,
    false,
  );
  const options = {
    baseOptions: { modelAssetPath: `${import.meta.env.BASE_URL}models/hand_landmarker.task` },
    runningMode: 'VIDEO',
    numHands: 2,
    minHandDetectionConfidence: 0.5,
    minHandPresenceConfidence: 0.5,
    minTrackingConfidence: 0.5,
  };
  try {
    return await HandLandmarker.createFromOptions(fileset, {
      ...options,
      baseOptions: { ...options.baseOptions, delegate: 'GPU' },
    });
  } catch (gpuError) {
    console.warn('GPU hand detector unavailable; retrying with CPU.', gpuError);
    return HandLandmarker.createFromOptions(fileset, {
      ...options,
      baseOptions: { ...options.baseOptions, delegate: 'CPU' },
    });
  }
}

export async function acquireHandPoseDetector() {
  if (disposalTimer) {
    clearTimeout(disposalTimer);
    disposalTimer = null;
  }
  detectorUsers += 1;
  if (!detectorPromise) {
    detectorPromise = createDetector().catch((error) => {
      detectorPromise = null;
      throw error;
    });
  }

  try {
    const detector = await detectorPromise;
    let released = false;
    return {
      detector,
      release() {
        if (released) return;
        released = true;
        detectorUsers -= 1;
        if (detectorUsers !== 0) return;
        disposalTimer = setTimeout(() => {
          if (detectorUsers !== 0 || !detectorPromise) return;
          detector.close();
          detectorPromise = null;
          disposalTimer = null;
        }, 1000);
      },
    };
  } catch (error) {
    detectorUsers -= 1;
    throw new Error(`Unable to initialize the local hand detector: ${error.message}`);
  }
}

export function extractPose(result) {
  return (result?.landmarks || []).map((landmarks, index) => ({
    handedness: result.handedness?.[index]?.[0]?.categoryName?.toLowerCase() || 'unknown',
    landmarks: landmarks.map(({ x, y, z }) => [x, y, z]),
  })).sort((left, right) => {
    if (left.handedness === right.handedness) return 0;
    if (left.handedness === 'left') return -1;
    if (right.handedness === 'left') return 1;
    return left.handedness.localeCompare(right.handedness);
  });
}

export function isStablePose(previousHands, currentHands, tolerance = 0.018) {
  if (!previousHands?.length || previousHands.length !== currentHands.length) return false;
  let totalDistance = 0;
  let pointCount = 0;
  for (let handIndex = 0; handIndex < currentHands.length; handIndex += 1) {
    if (previousHands[handIndex].handedness !== currentHands[handIndex].handedness) return false;
    const previous = previousHands[handIndex].landmarks;
    const current = currentHands[handIndex].landmarks;
    if (previous.length !== current.length) return false;
    for (let pointIndex = 0; pointIndex < current.length; pointIndex += 1) {
      const dx = previous[pointIndex][0] - current[pointIndex][0];
      const dy = previous[pointIndex][1] - current[pointIndex][1];
      totalDistance += Math.hypot(dx, dy);
      pointCount += 1;
    }
  }
  return pointCount > 0 && totalDistance / pointCount <= tolerance;
}

export function poseFingerprint(hands) {
  return hands
    .map((hand) => `${hand.handedness}:${hand.landmarks
      .map((point) => point.map((value) => Number(value).toFixed(2)).join(','))
      .join('|')}`)
    .join(';');
}
