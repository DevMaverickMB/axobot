/**
 * Launcher Button Component
 */

import { useStore } from '@/hooks';
import { ChatIcon, CloseIcon } from './Icons';

export function Launcher() {
  const { isOpen, setOpen, config } = useStore();

  const primaryColor = config?.primaryColor || '#4F46E5';

  return (
    <button
      className="axo-launcher"
      onClick={() => setOpen(!isOpen)}
      style={{ background: primaryColor }}
      aria-label={isOpen ? 'Close chat' : 'Open chat'}
    >
      {isOpen ? <CloseIcon /> : <ChatIcon />}
    </button>
  );
}
