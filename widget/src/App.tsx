/**
 * Main Widget App Component
 */

import { useEffect } from 'react';
import { useStore, useSession } from '@/hooks';
import { ChatWindow, Launcher } from '@/components';
import type { WidgetConfig } from '@/types';

interface AppProps {
  config: WidgetConfig;
}

export function App({ config }: AppProps) {
  const { setConfig } = useStore();

  // Initialize config
  useEffect(() => {
    setConfig(config);
  }, [config, setConfig]);

  // Initialize session
  useSession();

  const position = config.position || 'bottom-right';

  return (
    <div className={`axo-widget-root axo-widget-container axo-${position}`}>
      <Launcher />
      <ChatWindow />
    </div>
  );
}
