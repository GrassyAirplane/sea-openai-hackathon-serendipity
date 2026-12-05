export type AvatarResult = {
  jobId?: string;
  bodyId?: string;
  status: 'ready' | 'queued' | 'processing' | 'failed' | 'representative';
  modelUrl?: string;
  textureUrl?: string;
  previewUrl?: string;
  source?: string;
  error?: string;
};
export function safeAvatarModel(url?: string): string | undefined {
  return url && /^\/api\/avatars\/[0-9a-f-]{36}\/avatar\.glb$/.test(url) ? url : undefined;
}
