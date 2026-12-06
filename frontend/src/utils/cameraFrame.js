export function drawCameraFrame(
  context,
  video,
  sourceRect,
  destinationWidth,
  destinationHeight,
) {
  context.drawImage(
    video,
    sourceRect.x,
    sourceRect.y,
    sourceRect.width,
    sourceRect.height,
    0,
    0,
    destinationWidth,
    destinationHeight,
  );
}
