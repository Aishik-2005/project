"use client";

import React from "react";

export function TirangaBar({ className = "" }: { className?: string }) {
  return (
    <div
      aria-hidden="true"
      className={`w-full h-1.5 flex shrink-0 overflow-hidden ${className}`}
    >
      <div className="flex-1 bg-[#FF9933]" />
      <div className="flex-1 bg-white" />
      <div className="flex-1 bg-[#138808]" />
    </div>
  );
}

export function AshokaChakra({ className = "w-5 h-5" }: { className?: string }) {
  const spokes = Array.from({ length: 24 }, (_, i) => i * 15);
  return (
    <svg
      viewBox="0 0 100 100"
      className={className}
      fill="none"
      aria-hidden="true"
    >
      <circle cx="50" cy="50" r="44" stroke="#000080" strokeWidth="5" />
      <circle cx="50" cy="50" r="8" fill="#000080" />
      {spokes.map((deg) => (
        <line
          key={deg}
          x1="50"
          y1="50"
          x2="50"
          y2="8"
          stroke="#000080"
          strokeWidth="2.4"
          strokeLinecap="round"
          transform={`rotate(${deg} 50 50)`}
        />
      ))}
    </svg>
  );
}
