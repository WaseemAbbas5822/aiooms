"use client";
import { useState } from "react";
import Icon from "@/components/Icon";

// Shows the picture, or a quiet placeholder when there is no link or the link is not an image.
export default function SafeImg({ src, size = 28 }: { src?: string; size?: number }) {
  const [bad, setBad] = useState<string | null>(null);
  if (!src || bad === src) return <Icon name="image" size={size} />;
  // eslint-disable-next-line @next/next/no-img-element
  return <img src={src} alt="" className="h-full w-full object-cover" onError={() => setBad(src)} />;
}
