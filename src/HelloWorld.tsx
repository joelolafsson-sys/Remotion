import React from "react";
import {
  AbsoluteFill,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

export const HelloWorld: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  // Title springs in from below
  const titleProgress = spring({
    fps,
    frame,
    config: { damping: 12, stiffness: 100, mass: 0.5 },
    durationInFrames: 40,
  });

  const titleY = interpolate(titleProgress, [0, 1], [80, 0]);
  const titleOpacity = interpolate(titleProgress, [0, 1], [0, 1]);

  // Subtitle fades in after title
  const subtitleProgress = spring({
    fps,
    frame: frame - 20,
    config: { damping: 14, stiffness: 80, mass: 0.6 },
    durationInFrames: 40,
  });

  const subtitleOpacity = interpolate(subtitleProgress, [0, 1], [0, 1]);
  const subtitleY = interpolate(subtitleProgress, [0, 1], [30, 0]);

  // Circle pulse animation
  const pulseScale = interpolate(
    Math.sin((frame / fps) * Math.PI * 2),
    [-1, 1],
    [0.95, 1.05]
  );

  // Background gradient shift
  const hue = interpolate(frame, [0, 150], [220, 270], {
    extrapolateRight: "clamp",
  });

  return (
    <AbsoluteFill
      style={{
        background: `linear-gradient(135deg, hsl(${hue}, 70%, 20%) 0%, hsl(${hue + 40}, 60%, 10%) 100%)`,
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "center",
        fontFamily: "sans-serif",
      }}
    >
      {/* Decorative pulsing circle */}
      <div
        style={{
          position: "absolute",
          width: 400,
          height: 400,
          borderRadius: "50%",
          border: "2px solid rgba(255,255,255,0.15)",
          transform: `scale(${pulseScale})`,
        }}
      />
      <div
        style={{
          position: "absolute",
          width: 300,
          height: 300,
          borderRadius: "50%",
          border: "2px solid rgba(255,255,255,0.1)",
          transform: `scale(${1 / pulseScale})`,
        }}
      />

      {/* Title */}
      <h1
        style={{
          color: "white",
          fontSize: 72,
          fontWeight: 800,
          margin: 0,
          textAlign: "center",
          letterSpacing: "-2px",
          opacity: titleOpacity,
          transform: `translateY(${titleY}px)`,
          textShadow: "0 4px 20px rgba(0,0,0,0.4)",
        }}
      >
        Hello, Remotion!
      </h1>

      {/* Subtitle */}
      <p
        style={{
          color: "rgba(255,255,255,0.75)",
          fontSize: 28,
          fontWeight: 300,
          margin: "16px 0 0 0",
          letterSpacing: "2px",
          textTransform: "uppercase",
          opacity: subtitleOpacity,
          transform: `translateY(${subtitleY}px)`,
        }}
      >
        Animations í síma
      </p>
    </AbsoluteFill>
  );
};
