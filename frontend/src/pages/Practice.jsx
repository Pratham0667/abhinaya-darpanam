import { useEffect, useRef, useState } from 'react';
import { NavLink, useLocation, useParams, useSearchParams } from 'react-router-dom';
import logo from '../assets/images/Transparent_logo.png';
import MudraReferenceImage from '../components/MudraReferenceImage';
import {
  cancelSession,
  completeSession,
  getMudras,
  getSessions,
  startSession,
  submitRecognitionWindow,
} from '../services/recognitionService';
import {
  acquireHandPoseDetector,
  extractPose,
  isStablePose,
  poseFingerprint,
} from '../utils/handPoseDetector';
import { drawCameraFrame } from '../utils/cameraFrame';
import { formatPercentage } from '../utils/formatPercentage';
import { getRecognitionRequestErrorMessage } from '../utils/recognitionRequestError';
import './Practice.css';

const FRAME_SAMPLE_INTERVAL_MS = 200;
const REQUIRED_STABLE_FRAMES = 4;
const DEFAULT_RECOGNITION_WINDOW_SIZE = 5;

export default function Practice() {
  const { mudraId: routeMudraId } = useParams();
  const location = useLocation();
  const [searchParams] = useSearchParams();
  const videoRef = useRef(null);
  const streamRef = useRef(null);
  const timerRef = useRef(null);
  const detectorRef = useRef(null);
  const detectorLeaseRef = useRef(null);
  const detectorReadyPromiseRef = useRef(null);
  const detectorErrorRef = useRef('');
  const sessionRef = useRef(null);
  const cameraActiveRef = useRef(false);
  const recognitionPausedRef = useRef(false);
  const requestInFlightRef = useRef(false);
  const recognitionTaskRef = useRef(null);
  const previousPoseRef = useRef(null);
  const stableFrameCountRef = useRef(0);
  const predictionWindowRef = useRef([]);
  const windowFingerprintRef = useRef('');
  const windowStartedAtRef = useRef(0);
  const lastVideoTimestampRef = useRef(0);
  const lastDetectorDurationRef = useRef(0);
  const cameraStartInProgressRef = useRef(false);
  const sessionStartInProgressRef = useRef(false);
  const sessionActionInProgressRef = useRef(false);
  const sessionSetupRef = useRef(null);
  const setupKeyRef = useRef('');
  const requestedSetupKeyRef = useRef('');
  const componentMountedRef = useRef(false);
  const voiceEnabledRef = useRef(false);
  const lastSubmittedFingerprintRef = useRef('');
  const lastAnnouncementRef = useRef('');
  const lastAnnouncementAtRef = useRef(0);
  const lastNoHandAnnouncementRef = useRef(0);
  const toastTimerRef = useRef(null);

  const [mudras, setMudras] = useState([]);
  const [targetId, setTargetId] = useState(
    routeMudraId ||
    location.state?.targetMudraId ||
    searchParams.get('target_mudra_id') ||
    ''
  );
  const [mode, setMode] = useState(routeMudraId || location.state?.targetMudraId ? 'learning' : 'free_practice');
  const [session, setSession] = useState(null);
  const [lifecycleBusy, setLifecycleBusy] = useState(false);
  const [cameraActive, setCameraActive] = useState(false);
  const [cameraLoading, setCameraLoading] = useState(false);
  const [cameraError, setCameraError] = useState('');
  const [awaitingContinue, setAwaitingContinue] = useState(false);
  const [detectedHandCount, setDetectedHandCount] = useState(0);
  const [performanceMetrics, setPerformanceMetrics] = useState(null);
  const [recognition, setRecognition] = useState(null);
  const [outcome, setOutcome] = useState('idle');
  const [status, setStatus] = useState('');
  const [voiceEnabled, setVoiceEnabled] = useState(
    () => localStorage.getItem('ad_voice_enabled') !== 'false'
  );
  const [toast, setToast] = useState(null);
  const [feedbackDrawerOpen, setFeedbackDrawerOpen] = useState(false);
  const [referenceOpen, setReferenceOpen] = useState(false);
  voiceEnabledRef.current = voiceEnabled;

  useEffect(() => {
    let active = true;
    getMudras()
      .then((data) => {
        if (!active) return;
        setMudras(data.mudras || []);
      })
      .catch((error) => {
        if (active) setCameraError(error.message || 'Unable to load the mudra catalogue.');
      });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    sessionRef.current = session;
  }, [session]);

  useEffect(() => {
    predictionWindowRef.current = [];
    windowFingerprintRef.current = '';
    windowStartedAtRef.current = 0;
    previousPoseRef.current = null;
    stableFrameCountRef.current = 0;
    lastSubmittedFingerprintRef.current = '';
  }, [targetId]);

  useEffect(() => {
    cameraActiveRef.current = cameraActive;
  }, [cameraActive]);

  function stopCameraAndStream() {
    stopRecognitionLoop();
    streamRef.current?.getTracks().forEach((track) => track.stop());
    streamRef.current = null;
    cameraActiveRef.current = false;
    recognitionPausedRef.current = true;
    previousPoseRef.current = null;
    stableFrameCountRef.current = 0;
    resetPredictionWindow();
  }

  function resetPredictionWindow() {
    predictionWindowRef.current = [];
    windowFingerprintRef.current = '';
    windowStartedAtRef.current = 0;
  }

  function getRecognitionWindowSize(activeSession) {
    const configuredSize = Number(
      activeSession?.recognition_settings?.window_size,
    );
    return Number.isInteger(configuredSize) &&
      configuredSize >= 3 &&
      configuredSize <= 9
      ? configuredSize
      : DEFAULT_RECOGNITION_WINDOW_SIZE;
  }

  function stopRecognitionLoop() {
    if (timerRef.current) clearInterval(timerRef.current);
    timerRef.current = null;
  }

  async function ensureHandPoseDetector() {
    if (detectorRef.current) return detectorRef.current;
    if (!detectorReadyPromiseRef.current) {
      detectorReadyPromiseRef.current = acquireHandPoseDetector()
        .then((lease) => {
          if (!componentMountedRef.current) {
            lease.release();
            return null;
          }
          detectorLeaseRef.current = lease;
          detectorRef.current = lease.detector;
          return lease.detector;
        })
        .catch((error) => {
          detectorErrorRef.current = error.message;
          detectorReadyPromiseRef.current = null;
          if (componentMountedRef.current) setCameraError(error.message);
          return null;
        });
    }
    await detectorReadyPromiseRef.current;
    if (!detectorRef.current) {
      throw new Error(detectorErrorRef.current || 'The local hand detector is not ready.');
    }
    return detectorRef.current;
  }

  useEffect(() => {
    componentMountedRef.current = true;
    return () => {
      componentMountedRef.current = false;
      const activeSession = sessionRef.current;
      const pendingRecognition = recognitionTaskRef.current;
      const shouldCancel =
        activeSession?.status === 'active' &&
        !sessionActionInProgressRef.current;
      if (shouldCancel) sessionActionInProgressRef.current = true;
      requestedSetupKeyRef.current = '';
      stopCameraAndStream();
      detectorLeaseRef.current?.release();
      detectorLeaseRef.current = null;
      detectorRef.current = null;
      if ('speechSynthesis' in window) window.speechSynthesis.cancel();
      if (toastTimerRef.current) clearTimeout(toastTimerRef.current);
      if (shouldCancel) {
        Promise.resolve(pendingRecognition)
          .catch((error) => {
            console.error(
              'Recognition failed before Practice cleanup.',
              error?.message || 'Unknown recognition error.'
            );
          })
          .then(() => cancelSession(activeSession.id))
          .catch((error) => {
            console.error(
              'Unable to cancel the active practice session after leaving Practice.',
              error?.message || 'Unknown cancellation error.'
            );
          });
      }
    };
  }, []);

  function showToast(type, message) {
    setToast({ type, message });
    if (toastTimerRef.current) clearTimeout(toastTimerRef.current);
    toastTimerRef.current = setTimeout(() => setToast(null), 3500);
  }

  function announceResult(nextOutcome, message, fingerDetails) {
    showToast(
      nextOutcome === 'correct' || nextOutcome === 'recognized'
        ? 'success'
        : nextOutcome === 'uncertain' || nextOutcome === 'no_hand'
          ? 'warning'
          : 'error',
      message
    );

    if (!voiceEnabledRef.current || !('speechSynthesis' in window)) return;
    const needsCorrection = Object.entries(fingerDetails || {})
      .filter(([, detail]) => detail?.status === 'needs_adjustment')
      .map(([finger]) => finger);
    let voiceMessage = message;
    if (needsCorrection.length === 1) {
      voiceMessage += ` Your ${needsCorrection[0]} finger needs adjustment.`;
    } else if (needsCorrection.length > 1) {
      voiceMessage += ` ${needsCorrection.length} fingers need adjustment.`;
    }

    const now = Date.now();
    if (
      voiceMessage === lastAnnouncementRef.current &&
      now - lastAnnouncementAtRef.current < 8000
    ) return;
    if (now - lastAnnouncementAtRef.current < 2500) return;

    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(voiceMessage);
    utterance.rate = 0.95;
    utterance.pitch = 1;
    window.speechSynthesis.speak(utterance);
    lastAnnouncementRef.current = voiceMessage;
    lastAnnouncementAtRef.current = now;
  }

  function toggleVoice() {
    setVoiceEnabled((current) => {
      const next = !current;
      localStorage.setItem('ad_voice_enabled', String(next));
      if (!next && 'speechSynthesis' in window) window.speechSynthesis.cancel();
      return next;
    });
  }

  async function startCamera() {
    if (cameraStartInProgressRef.current || streamRef.current) return;
    if (sessionActionInProgressRef.current || sessionRef.current?.status !== 'active') {
      setCameraError('Start a practice session before using the camera.');
      return;
    }
    if (!navigator.mediaDevices?.getUserMedia) {
      setCameraError('Camera access is not supported by this browser.');
      return;
    }

    setCameraError('');
    setCameraLoading(true);
    cameraStartInProgressRef.current = true;
    try {
      await ensureHandPoseDetector();
      const stream = await navigator.mediaDevices.getUserMedia({
        video: {
          facingMode: 'user',
          width: { ideal: 640 },
          height: { ideal: 480 },
          aspectRatio: { ideal: 4 / 3 },
        },
        audio: false,
      });
      if (sessionRef.current?.status !== 'active' || sessionActionInProgressRef.current) {
        stream.getTracks().forEach((track) => track.stop());
        return;
      }
      streamRef.current = stream;
      setCameraActive(true);
      cameraActiveRef.current = true;
      recognitionPausedRef.current = false;
      setAwaitingContinue(false);
      setDetectedHandCount(0);
      previousPoseRef.current = null;
      stableFrameCountRef.current = 0;
      resetPredictionWindow();
      lastSubmittedFingerprintRef.current = '';
      stopRecognitionLoop();
      timerRef.current = setInterval(
        queueRecognitionFrame,
        FRAME_SAMPLE_INTERVAL_MS,
      );
    } catch (error) {
      stopCameraAndStream();
      if (componentMountedRef.current) {
        if (error?.name === 'NotAllowedError') {
          setCameraError('Camera permission was denied. Allow camera access and try again.');
        } else {
          setCameraError(error.message || 'Unable to access the camera.');
        }
        setCameraActive(false);
      }
    } finally {
      cameraStartInProgressRef.current = false;
      if (componentMountedRef.current) setCameraLoading(false);
    }
  }

  function stopCamera() {
    stopCameraAndStream();
    setCameraActive(false);
    setAwaitingContinue(false);
    setStatus('Camera stopped.');
  }

  function continuePractising() {
    if (!sessionRef.current || sessionRef.current.status !== 'active') return;
    if (!cameraActiveRef.current) {
      startCamera();
      return;
    }
    if (requestInFlightRef.current) return;
    recognitionPausedRef.current = false;
    previousPoseRef.current = null;
    stableFrameCountRef.current = 0;
    resetPredictionWindow();
    lastSubmittedFingerprintRef.current = '';
    setAwaitingContinue(false);
    setRecognition(null);
    setOutcome('idle');
    setStatus('Hold a new pose steady for recognition.');
    stopRecognitionLoop();
    timerRef.current = setInterval(
      queueRecognitionFrame,
      FRAME_SAMPLE_INTERVAL_MS,
    );
  }

  function queueRecognitionFrame() {
    const task = recognizeCurrentFrame();
    recognitionTaskRef.current = task;
    task.finally(() => {
      if (recognitionTaskRef.current === task) recognitionTaskRef.current = null;
    });
  }

  async function captureVideoFrame(video) {
    const sourceWidth = video.videoWidth;
    const sourceHeight = video.videoHeight;
    const targetAspect = 4 / 3;
    const sourceAspect = sourceWidth / sourceHeight;
    let cropX = 0;
    let cropY = 0;
    let cropWidth = sourceWidth;
    let cropHeight = sourceHeight;

    if (sourceAspect > targetAspect) {
      cropWidth = sourceHeight * targetAspect;
      cropX = (sourceWidth - cropWidth) / 2;
    } else if (sourceAspect < targetAspect) {
      cropHeight = sourceWidth / targetAspect;
      cropY = (sourceHeight - cropHeight) / 2;
    }

    const canvas = document.createElement('canvas');
    canvas.width = Math.round(cropWidth);
    canvas.height = Math.round(cropHeight);
    if (!canvas.width || !canvas.height) {
      throw new Error('The webcam frame is not ready.');
    }
    const context = canvas.getContext('2d');
    if (!context) throw new Error('Unable to prepare a webcam frame.');
    drawCameraFrame(
      context,
      video,
      { x: cropX, y: cropY, width: cropWidth, height: cropHeight },
      canvas.width,
      canvas.height,
    );
    return new Promise((resolve, reject) => {
      canvas.toBlob(
        (blob) => blob
          ? resolve(blob)
          : reject(new Error('Unable to encode the webcam frame.')),
        'image/jpeg',
        0.82
      );
    });
  }

  async function reconcileInactiveSession(sessionId) {
    try {
      const response = await getSessions();
      const latest = (response.sessions || []).find((item) => item.id === sessionId);
      sessionRef.current = latest || null;
      setSession(latest || null);
    } catch (error) {
      setStatus(
        `Recognition stopped because the session is inactive. Unable to refresh session state: ${error.message}`
      );
    }
  }

  async function recognizeCurrentFrame() {
    if (
      !cameraActiveRef.current ||
      recognitionPausedRef.current ||
      requestInFlightRef.current ||
      sessionActionInProgressRef.current ||
      sessionRef.current?.status !== 'active' ||
      !videoRef.current ||
      !detectorRef.current
    ) return;
    if (videoRef.current.readyState < 2) return;

    requestInFlightRef.current = true;
    const activeSession = sessionRef.current;
    const currentMode = activeSession.mode;
    try {
      const video = videoRef.current;
      const inferenceStarted = performance.now();
      const timestamp = Math.max(performance.now(), lastVideoTimestampRef.current + 1);
      lastVideoTimestampRef.current = timestamp;
      const detectedPose = detectorRef.current.detectForVideo(video, timestamp);
      lastDetectorDurationRef.current = performance.now() - inferenceStarted;
      if (
        !cameraActiveRef.current ||
        recognitionPausedRef.current ||
        sessionActionInProgressRef.current ||
        sessionRef.current?.id !== activeSession.id
      ) return;

      const hands = extractPose(detectedPose);
      setDetectedHandCount(hands.length);
      if (!hands.length) {
        previousPoseRef.current = null;
        stableFrameCountRef.current = 0;
        resetPredictionWindow();
        setOutcome('no_hand');
        setStatus(
          'No hand detected. Position your hand clearly inside the camera frame.',
        );
        const now = Date.now();
        if (now - lastNoHandAnnouncementRef.current >= 5000) {
          showToast(
            'warning',
            'No hand detected. Position your hand clearly inside the camera frame.',
          );
          announceResult(
            'no_hand',
            'No hand detected. Position your hand clearly inside the camera frame.',
            {}
          );
          lastNoHandAnnouncementRef.current = now;
        }
        return;
      }

      const selectedTarget = mudras.find(
        (mudra) => Number(mudra.id) === Number(activeSession.target_mudra_id),
      );
      const requiredHandCount = currentMode === 'learning'
        ? Number(selectedTarget?.hands_required || 1)
        : 1;
      if (hands.length !== requiredHandCount) {
        previousPoseRef.current = hands;
        stableFrameCountRef.current = 0;
        resetPredictionWindow();
        setOutcome('uncertain');
        setStatus(requiredHandCount > 1
          ? 'Both hands must be visible for this mudra.'
          : `This ${currentMode === 'learning' ? 'target mudra' : 'recognizer'} requires one visible hand; ${hands.length} detected.`);
        return;
      }

      const poseIsStable = isStablePose(previousPoseRef.current, hands);
      if (poseIsStable) {
        stableFrameCountRef.current += 1;
      } else {
        stableFrameCountRef.current = 1;
        resetPredictionWindow();
      }
      previousPoseRef.current = hands;
      if (stableFrameCountRef.current < 2) {
        setStatus('Hold the pose steady...');
        return;
      }

      const fingerprint = poseFingerprint(hands);
      if (
        predictionWindowRef.current.length === 0 &&
        fingerprint === lastSubmittedFingerprintRef.current
      ) {
        setStatus(
          'Pose already recorded. Press Continue practising to start another attempt.',
        );
        return;
      }

      const frame = await captureVideoFrame(video);
      if (
        !cameraActiveRef.current ||
        sessionActionInProgressRef.current ||
        sessionRef.current?.id !== activeSession.id
      ) return;

      if (predictionWindowRef.current.length === 0) {
        windowFingerprintRef.current = fingerprint;
        windowStartedAtRef.current = performance.now();
      }
      predictionWindowRef.current.push(frame);
      const windowSize = getRecognitionWindowSize(activeSession);
      setOutcome('idle');
      setStatus(
        `Stabilizing predictions (${predictionWindowRef.current.length}/${windowSize} frames)...`,
      );
      if (
        predictionWindowRef.current.length < windowSize ||
        stableFrameCountRef.current < REQUIRED_STABLE_FRAMES
      ) return;

      const frames = predictionWindowRef.current.slice();
      const eventStarted = windowStartedAtRef.current;
      const submittedFingerprint = windowFingerprintRef.current;
      resetPredictionWindow();
      recognitionPausedRef.current = true;
      stopRecognitionLoop();
      setAwaitingContinue(false);
      setStatus('Frame window captured. Stabilizing recognition...');

      const requestStarted = performance.now();
      const response = await submitRecognitionWindow(activeSession.id, frames);
      const requestDuration = performance.now() - requestStarted;
      const eventDuration = eventStarted
        ? performance.now() - eventStarted
        : requestDuration;
      if (
        !componentMountedRef.current ||
        sessionActionInProgressRef.current ||
        sessionRef.current?.id !== activeSession.id
      ) return;
      lastSubmittedFingerprintRef.current = submittedFingerprint;
      const serverPhases = response.performance?.phases_ms || {};
      setPerformanceMetrics({
        detector_ms: Number(lastDetectorDurationRef.current.toFixed(2)),
        api_ms: Number(requestDuration.toFixed(2)),
        landmark_extraction_ms:
          serverPhases.window_landmark_extraction_ms ?? null,
        event_ms: Number(eventDuration.toFixed(2)),
        server_ms: response.performance?.processing_time_ms ?? null,
        server_phases: serverPhases,
        vector_search_ms: response.performance?.vector_search_ms ?? null,
      });
      setRecognition(response);

      if (response.outcome === 'correct' && currentMode === 'learning') {
        setOutcome('correct');
        announceResult(
          'correct',
          `Excellent! You performed ${targetMudraNameRef.current || 'the selected mudra'} correctly.`,
          response.feedback?.finger_feedback
        );
      } else if (response.outcome === 'incorrect' && currentMode === 'learning') {
        setOutcome('incorrect');
        announceResult(
          'incorrect',
          `You are practising ${targetMudraNameRef.current || 'the selected mudra'}, but I detected ${response.recognition?.predicted_mudra || 'another mudra'}.`,
          response.feedback?.finger_feedback
        );
      } else if (response.outcome === 'uncertain') {
        setOutcome('uncertain');
        announceResult(
          'uncertain',
          'I could not confidently identify your mudra. Please hold your hand steady and try again.',
          {}
        );
      } else if (response.outcome === 'no_hand_detected') {
        setDetectedHandCount(0);
        setOutcome('no_hand');
        announceResult(
          'no_hand',
          'No hand detected by the recognition pipeline. Press Continue to scan again.',
          {}
        );
      } else if (response.outcome === 'recognized' && currentMode === 'free_practice') {
        setOutcome('recognized');
        announceResult(
          'recognized',
          `${response.recognition?.predicted_mudra || 'A mudra'} was detected in Free Practice.`,
          {}
        );
      } else {
        setOutcome('idle');
        setStatus(
          'The server saved a recognition response with an unsupported outcome. Check practice history before trying again.',
        );
        setAwaitingContinue(true);
        return;
      }

      setAwaitingContinue(true);
      setStatus('Recognition paused. Press Continue practising when you are ready.');
    } catch (error) {
      if (!componentMountedRef.current) return;
      recognitionPausedRef.current = true;
      stopRecognitionLoop();
      setAwaitingContinue(error.status !== 404 && error.status !== 409);
      setStatus(getRecognitionRequestErrorMessage(error));
      if (error.status === 404 || error.status === 409) {
        await reconcileInactiveSession(activeSession.id);
      }
    } finally {
      requestInFlightRef.current = false;
    }
  }

  async function ensureLearningSession(mudra) {
    if (!mudra) return null;
    const setupKey = `learning:${mudra.id}`;
    if (sessionRef.current?.status === 'active' &&
        sessionRef.current.mode === 'learning' &&
        Number(sessionRef.current.target_mudra_id) === Number(mudra.id)) {
      return sessionRef.current;
    }
    if (sessionSetupRef.current?.key === setupKey) return sessionSetupRef.current.promise;

    const promise = (async () => {
      if (sessionRef.current?.status === 'active') {
        const previousSession = sessionRef.current;
        stopRecognitionLoop();
        recognitionPausedRef.current = true;
        await recognitionTaskRef.current;
        await cancelSession(previousSession.id);
        sessionRef.current = null;
        if (componentMountedRef.current) setSession(null);
      }
      const sessionsResponse = await getSessions();
      const existing = (sessionsResponse.sessions || []).find(
        (item) => item.status === 'active' && item.mode === 'learning' &&
          Number(item.target_mudra_id) === Number(mudra.id)
      );
      let activeSession = existing;
      if (!activeSession) {
        const created = await startSession('learning', Number(mudra.id));
        activeSession = created.session;
      }
      if (requestedSetupKeyRef.current !== setupKey) {
        if (activeSession.status === 'active') await cancelSession(activeSession.id);
        return null;
      }
      setSession(activeSession);
      sessionRef.current = activeSession;
      lastSubmittedFingerprintRef.current = '';
      return activeSession;
    })();

    sessionSetupRef.current = { key: setupKey, promise };
    try {
      return await promise;
    } catch (error) {
      if (requestedSetupKeyRef.current === setupKey) {
        setCameraError(error.message || 'Unable to create the Learning Mode session.');
      }
      return null;
    } finally {
      if (sessionSetupRef.current?.promise === promise) sessionSetupRef.current = null;
    }
  }

  useEffect(() => {
    if (!mudras.length) return;
    const directTargetId = routeMudraId || searchParams.get('target_mudra_id') ||
      location.state?.targetMudraId;
    if (!directTargetId) {
      if (location.pathname === '/practice') {
        setupKeyRef.current = 'free-practice-route';
        requestedSetupKeyRef.current = '';
        setMode('free_practice');
        setTargetId('');

        const previousSession = sessionRef.current;
        if (
          previousSession?.status === 'active' &&
          previousSession.mode === 'learning' &&
          !sessionActionInProgressRef.current
        ) {
          sessionActionInProgressRef.current = true;
          setLifecycleBusy(true);
          stopCamera();
          sessionRef.current = null;
          setSession(null);
          setRecognition(null);
          setOutcome('idle');
          Promise.resolve(recognitionTaskRef.current)
            .catch((error) => {
              console.error(
                'Recognition failed while leaving Learning Mode.',
                error?.message || 'Unknown recognition error.'
              );
            })
            .then(() => cancelSession(previousSession.id))
            .catch((error) => {
              if (componentMountedRef.current) {
                setStatus(error.message || 'Unable to cancel the Learning Mode session.');
              }
            })
            .finally(() => {
              sessionActionInProgressRef.current = false;
              if (componentMountedRef.current) setLifecycleBusy(false);
            });
        } else if (previousSession?.mode === 'learning') {
          sessionRef.current = null;
          setSession(null);
          setRecognition(null);
          setOutcome('idle');
        }
      }
      return;
    }

    const mudra = mudras.find((item) => Number(item.id) === Number(directTargetId));
    if (!mudra) {
      setCameraError('The selected mudra is invalid or unavailable.');
      setMode('learning');
      setTargetId('');
      return;
    }

    const setupKey = `learning:${mudra.id}`;
    if (setupKeyRef.current === setupKey) return;
    setupKeyRef.current = setupKey;
    requestedSetupKeyRef.current = setupKey;
    setMode('learning');
    setTargetId(String(mudra.id));
    ensureLearningSession(mudra).then((created) => {
      if (!created) return;
      if (streamRef.current) {
        continuePractising();
      } else {
        startCamera();
      }
    });
  }, [mudras, routeMudraId, location.state, location.pathname, searchParams]);

  async function startFreePractice() {
    if (sessionStartInProgressRef.current || sessionActionInProgressRef.current) return;
    sessionStartInProgressRef.current = true;
    setLifecycleBusy(true);
    setCameraError('');
    setOutcome('idle');
    setRecognition(null);
    lastSubmittedFingerprintRef.current = '';
    setMode('free_practice');
    setTargetId('');
    try {
      const response = await startSession('free_practice');
      if (!componentMountedRef.current) {
        await cancelSession(response.session.id).catch((error) => {
          console.error(
            'Unable to cancel Free Practice created during navigation.',
            error?.message || 'Unknown cancellation error.'
          );
        });
        return;
      }
      setSession(response.session);
      sessionRef.current = response.session;
      await startCamera();
    } catch (error) {
      if (componentMountedRef.current) {
        setCameraError(error.message || 'Unable to start Free Practice.');
      }
    } finally {
      sessionStartInProgressRef.current = false;
      if (componentMountedRef.current) setLifecycleBusy(false);
    }
  }

  async function complete() {
    const activeSession = sessionRef.current;
    if (
      !activeSession ||
      activeSession.status !== 'active' ||
      sessionActionInProgressRef.current
    ) return;
    sessionActionInProgressRef.current = true;
    setLifecycleBusy(true);
    stopCamera();
    try {
      await recognitionTaskRef.current;
      const response = await completeSession(activeSession.id);
      sessionRef.current = response.session;
      setSession(response.session);
      setStatus('Practice session completed.');
    } catch (error) {
      if (componentMountedRef.current) {
        if (error.status === 404 || error.status === 409) {
          await reconcileInactiveSession(activeSession.id);
        }
        setStatus(error.message || 'Unable to complete the session.');
      }
    } finally {
      sessionActionInProgressRef.current = false;
      if (componentMountedRef.current) setLifecycleBusy(false);
    }
  }

  async function cancel() {
    const activeSession = sessionRef.current;
    if (
      !activeSession ||
      activeSession.status !== 'active' ||
      sessionActionInProgressRef.current
    ) return;
    sessionActionInProgressRef.current = true;
    setLifecycleBusy(true);
    stopCamera();
    try {
      await recognitionTaskRef.current;
      await cancelSession(activeSession.id);
      sessionRef.current = null;
      setSession(null);
      setRecognition(null);
      setOutcome('idle');
      setStatus('Practice session cancelled.');
    } catch (error) {
      if (componentMountedRef.current) {
        if (error.status === 404 || error.status === 409) {
          await reconcileInactiveSession(activeSession.id);
        }
        setStatus(error.message || 'Unable to cancel the session.');
      }
    } finally {
      sessionActionInProgressRef.current = false;
      if (componentMountedRef.current) setLifecycleBusy(false);
    }
  }

  const targetMudra = mudras.find((mudra) => Number(mudra.id) === Number(targetId));
  const targetMudraNameRef = useRef(targetMudra?.name);
  targetMudraNameRef.current = targetMudra?.name;
  const predictedName = ['correct', 'incorrect', 'recognized'].includes(recognition?.outcome)
    ? recognition?.recognition?.predicted_mudra
    : null;
  const similarity = recognition?.recognition?.similarity_score;
  const fingerFeedback = recognition?.feedback?.finger_feedback || {};

  let outcomeTitle = 'Waiting for recognition';
  let outcomeMessage = 'Position one hand clearly inside the camera frame.';
  if (outcome === 'correct') {
    outcomeTitle = 'CORRECT';
    outcomeMessage = 'Correct! You performed the selected mudra.';
  } else if (outcome === 'incorrect') {
    outcomeTitle = 'INCORRECT';
    outcomeMessage = `Incorrect mudra. You are practising ${targetMudra?.name || 'the selected mudra'}, but the system detected ${predictedName || 'another mudra'}.`;
  } else if (outcome === 'uncertain') {
    outcomeTitle = 'UNCERTAIN';
    outcomeMessage = 'We could not confidently identify your mudra. Adjust your hand position and try again.';
  } else if (outcome === 'no_hand') {
    outcomeTitle = 'NO HAND DETECTED';
    outcomeMessage = 'Position your hand clearly inside the camera frame.';
  } else if (outcome === 'recognized') {
    outcomeTitle = 'RECOGNIZED';
    outcomeMessage = `${predictedName || 'Mudra'} was detected in Free Practice.`;
  }

  return (
    <>
      <header className="practice-navbar">
        <div className="practice-brand">
          <div className="practice-brand__seal"><img src={logo} alt="Abhinaya Darpanam logo" /></div>
          <div><strong>Abhinaya Darpanam</strong><small>PRACTICE DASHBOARD</small></div>
        </div>
        <nav className="practice-nav">
          <NavLink to="/dashboard">Overview</NavLink>
          <NavLink to="/practice" className={({ isActive }) => isActive ? 'is-active' : ''}>Practice</NavLink>
          <NavLink to="/progress">Progress</NavLink>
          <NavLink to="/profile">Profile</NavLink>
        </nav>
        <button
          type="button"
          className="voice-toggle"
          onClick={toggleVoice}
          aria-pressed={voiceEnabled}
        >
          {voiceEnabled ? 'Voice on' : 'Voice off'}
        </button>
      </header>

      <main className="practice-page">
        {toast && (
          <div className={`practice-toast toast-${toast.type}`} role="status">
            {toast.message}
          </div>
        )}
        <div className="mobile-learning-controls">
          <button type="button" onClick={() => setReferenceOpen((open) => !open)}>
            {referenceOpen ? 'Hide reference' : 'Reference'}
          </button>
          <button type="button" onClick={() => setFeedbackDrawerOpen((open) => !open)}>
            {feedbackDrawerOpen ? 'Close feedback' : 'Feedback'}
          </button>
        </div>
        <section className="practice-info" aria-label="Practice information">
          <div><span>Mode</span><strong>{mode === 'learning' ? 'Learning Mode' : 'Free Practice'}</strong></div>
          <div><span>Target</span><strong>{targetMudra?.name || (mode === 'learning' ? 'Loading target' : 'None')}</strong></div>
          <div><span>Session</span><strong>{session?.status || 'Not started'}</strong></div>
          <div><span>Recognition</span><strong>{status || outcomeTitle}</strong></div>
        </section>

        <section className="learning-layout">
          <article className="practice-card reference-card">
            <div className="card-heading">
              <div><h2>Reference mudra</h2><p>Use the target form as your visual guide.</p></div>
              <button
                type="button"
                className="reference-mobile-toggle"
                onClick={() => setReferenceOpen((open) => !open)}
                aria-expanded={referenceOpen}
              >
                {referenceOpen ? 'Hide reference' : 'View reference'}
              </button>
            </div>
            <div className={`reference-image-frame${referenceOpen ? ' mobile-reference-open' : ''}`}>
              <MudraReferenceImage
                mudra={targetMudra}
                className="practice-reference-image"
                fallbackClassName="reference-placeholder"
              >
                  <span>◎</span>
                  <strong>Reference image not available</strong>
                  <p>No reference image is available for this mudra.</p>
              </MudraReferenceImage>
            </div>
            <h3 className="reference-name">{targetMudra?.name || 'Select a mudra'}</h3>
          </article>

          <article className="practice-card camera-card">
            <div className="card-heading">
              <div><h2>Live webcam</h2><p>Keep the required number of hands clearly visible.</p></div>
            </div>
            <div className="practice-preview">
              {cameraActive ? (
                <video
                  ref={(video) => {
                    videoRef.current = video;
                    if (video && streamRef.current) {
                      video.srcObject = streamRef.current;
                    }
                  }}
                  className="camera-video"
                  autoPlay
                  muted
                  playsInline
                  onLoadedMetadata={(event) => event.currentTarget.play().catch((error) => {
                    if (componentMountedRef.current) {
                      setCameraError(error.message || 'Unable to start webcam playback.');
                    }
                  })}
                />
              ) : (
                <div className="preview-placeholder">
                  <div className="camera-symbol">◎</div>
                  <h3>{cameraLoading ? 'Starting camera...' : 'Camera is not active'}</h3>
                  <p>{cameraError || 'Start a session to enable the webcam.'}</p>
                </div>
              )}
            </div>
            {cameraError && <p className="practice-error" role="alert">{cameraError}</p>}
            {status && cameraActive && <p className="camera-status" role="status">{status}</p>}
            {cameraActive && (
              <p className="camera-hand-count" aria-live="polite">
                Hands detected: {detectedHandCount}
              </p>
            )}
            {performanceMetrics && (
              <p className="camera-performance" aria-live="polite">
                Detector {performanceMetrics.detector_ms} ms · Batch landmark extraction {performanceMetrics.landmark_extraction_ms ?? '—'} ms · Window API {performanceMetrics.api_ms} ms · Total {performanceMetrics.event_ms} ms
                {performanceMetrics.server_ms != null
                  ? ` · Server ${performanceMetrics.server_ms} ms`
                  : ''}
                {performanceMetrics.server_phases && (
                  <span className="camera-performance-detail">
                    Server phases: session {performanceMetrics.server_phases.session_lookup_ms ?? '—'} ms · target {performanceMetrics.server_phases.target_lookup_ms ?? '—'} ms · recognize {performanceMetrics.server_phases.recognition_ms ?? '—'} ms · feedback {performanceMetrics.server_phases.feedback_ms ?? '—'} ms · save {performanceMetrics.server_phases.persist_ms ?? '—'} ms
                    {performanceMetrics.vector_search_ms?.vector_query_ms != null
                      ? ` · Vector DB acquire ${performanceMetrics.vector_search_ms.connection_acquire_ms} ms, query ${performanceMetrics.vector_search_ms.vector_query_ms} ms, release ${performanceMetrics.vector_search_ms.connection_release_ms} ms`
                      : ''}
                  </span>
                )}
              </p>
            )}
            <div className="practice-actions">
              {!session && mode === 'free_practice' && (
                <button type="button" className="practice-button primary-button" onClick={startFreePractice} disabled={lifecycleBusy}>
                  Start Free Practice
                </button>
              )}
              {session?.status === 'active' && cameraActive && (
                <button type="button" className="practice-button secondary-button" onClick={stopCamera} disabled={lifecycleBusy}>Stop camera</button>
              )}
              {session?.status === 'active' && cameraActive && awaitingContinue && (
                <button type="button" className="practice-button primary-button" onClick={continuePractising} disabled={lifecycleBusy}>
                  Continue practising
                </button>
              )}
              {session?.status === 'active' && !cameraActive && (
                <button type="button" className="practice-button primary-button" onClick={startCamera} disabled={lifecycleBusy || cameraLoading}>Restart camera</button>
              )}
              {session?.status === 'active' && (
                <>
                  <button type="button" className="practice-button" onClick={complete} disabled={lifecycleBusy}>Complete</button>
                  <button type="button" className="clear-image-button" onClick={cancel} disabled={lifecycleBusy}>Cancel session</button>
                </>
              )}
            </div>
          </article>

          <aside className={`recognition-card practice-card${feedbackDrawerOpen ? ' feedback-drawer-open' : ''}`}>
            <div className={`outcome-badge outcome-${outcome}`}>{outcomeTitle}</div>
            <h2>Recognition results</h2>
            {mode === 'learning' && (
              <div className="result-row"><span>Target mudra</span><strong>{targetMudra?.name || 'Unavailable'}</strong></div>
            )}
            {mode === 'free_practice' && (
              <div className="result-row"><span>Mode</span><strong>Free Practice</strong></div>
            )}
            <div className="result-row"><span>{mode === 'learning' ? 'Detected mudra' : 'Predicted mudra'}</span><strong>{predictedName || (recognition?.outcome === 'uncertain' ? 'Uncertain' : 'No prediction')}</strong></div>
            <div className="result-row"><span>Similarity</span><strong>{formatPercentage(similarity)}</strong></div>
            {recognition?.stabilization && (
              <>
                <div className="result-row">
                  <span>Valid frame agreement</span>
                  <strong>
                    {recognition.stabilization.agreement_count}/
                    {recognition.stabilization.valid_prediction_count}
                    {' '}({formatPercentage(
                      recognition.stabilization.agreement_ratio,
                    )})
                  </strong>
                </div>
                <div className="result-row">
                  <span>Required agreement</span>
                  <strong>{formatPercentage(
                    recognition.stabilization.minimum_agreement,
                  )}</strong>
                </div>
              </>
            )}
            <p className="outcome-message">{outcomeMessage}</p>

            {recognition?.outcome === 'uncertain' && recognition.recognition?.matches?.length > 0 && (
              <section className="recognition-candidates" aria-label="Nearest mudra candidates">
                <h3>Nearest mudra candidates (not accepted)</h3>
                {recognition.recognition.matches.map((match) => (
                  <div className="result-row" key={match.mudra_id}>
                    <span>{match.mudra_name}</span>
                    <strong>Similarity {formatPercentage(match.similarity_score)}</strong>
                  </div>
                ))}
              </section>
            )}

            <div className="finger-feedback">
              <h3>Finger-wise feedback</h3>
              {recognition?.feedback?.reliability === 'limited' && (
                <p className="feedback-reliability-note">
                  {recognition.feedback.reliability_message ||
                    'Statistical reference comparison only; a reliable correction direction is not available.'}
                </p>
              )}
              {recognition?.feedback?.status === 'unavailable' ? (
                <p className="feedback-reliability-note" role="status">
                  Finger feedback is temporarily unavailable. The recognition result is unaffected.
                </p>
              ) : ['correct', 'incorrect'].includes(outcome) && Object.keys(fingerFeedback).length ? Object.entries(fingerFeedback).map(([finger, detail]) => (
                <div className="finger-row" key={finger}>
                  <div>
                    <strong>{finger[0].toUpperCase() + finger.slice(1)} finger</strong>
                    <span>
                      {detail.status === 'close'
                        ? 'Within training-set tolerance'
                        : detail.status === 'needs_adjustment'
                          ? 'Outside training-set tolerance'
                          : 'Unable to determine a reliable correction'}
                    </span>
                  </div>
                  <p>
                    {detail.deviation != null && detail.threshold != null
                      ? `Deviation ${Number(detail.deviation).toFixed(4)}; tolerance ${Number(detail.threshold).toFixed(4)}. `
                      : ''}
                    {detail.status === 'close'
                      ? detail.message
                      : detail.status === 'needs_adjustment'
                        ? detail.message
                        : 'Unable to determine a reliable correction for this finger.'}
                  </p>
                </div>
              )) : (
                <p>
                  {['uncertain', 'no_hand'].includes(outcome)
                    ? 'Unable to determine a reliable correction until recognition is confident.'
                    : 'No finger-wise feedback is available until a recognized attempt is returned.'}
                </p>
              )}
            </div>
            <button
              type="button"
              className="feedback-drawer-toggle"
              onClick={() => setFeedbackDrawerOpen((open) => !open)}
              aria-expanded={feedbackDrawerOpen}
            >
              {feedbackDrawerOpen ? 'Close corrections' : 'Show corrections'}
            </button>
          </aside>
        </section>
      </main>
    </>
  );
}
