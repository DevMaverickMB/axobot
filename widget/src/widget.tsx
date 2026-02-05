/**
 * Widget Entry Point
 * This file is the main entry for the embeddable widget.
 * It handles Shadow DOM mounting and initialization.
 */

import React from 'react';
import ReactDOM from 'react-dom/client';
import { App } from './App';
import type { WidgetConfig } from '@/types';

// Import styles as string for Shadow DOM injection
import widgetStyles from './styles/widget.css?inline';

// Widget version
const VERSION = '0.1.0';

// Global widget instance
let widgetRoot: ReactDOM.Root | null = null;
let widgetContainer: HTMLElement | null = null;

/**
 * Mount the widget to a Shadow DOM container
 */
function mountWidget(config: WidgetConfig): void {
  // Check if already mounted
  if (widgetContainer) {
    console.warn('[AxoBot] Widget already mounted');
    return;
  }

  // Validate config
  if (!config.tenantId) {
    console.error('[AxoBot] Missing required config: tenantId');
    return;
  }

  console.log(`[AxoBot] Initializing widget v${VERSION}`);

  // Create host container
  const host = document.createElement('div');
  host.id = 'axobot-widget-host';
  host.style.cssText = `
    position: fixed;
    ${config.position === 'bottom-left' ? 'left: 20px' : 'right: 20px'};
    bottom: 20px;
    z-index: ${config.zIndex || 999999};
  `;
  document.body.appendChild(host);

  // Create Shadow DOM
  const shadow = host.attachShadow({ mode: 'open' });

  // Inject styles into Shadow DOM
  const styleSheet = document.createElement('style');
  styleSheet.textContent = widgetStyles;
  shadow.appendChild(styleSheet);

  // Set CSS custom properties for theming
  if (config.primaryColor) {
    styleSheet.textContent += `
      :host {
        --axo-primary-color: ${config.primaryColor};
      }
    `;
  }
  if (config.secondaryColor) {
    styleSheet.textContent += `
      :host {
        --axo-secondary-color: ${config.secondaryColor};
      }
    `;
  }

  // Create mount point inside Shadow DOM
  const mountPoint = document.createElement('div');
  mountPoint.id = 'axobot-root';
  shadow.appendChild(mountPoint);

  // Mount React app
  widgetRoot = ReactDOM.createRoot(mountPoint);
  widgetRoot.render(
    <React.StrictMode>
      <App config={config} />
    </React.StrictMode>
  );

  widgetContainer = host;
  console.log('[AxoBot] Widget mounted successfully');
}

/**
 * Unmount the widget
 */
function unmountWidget(): void {
  if (widgetRoot) {
    widgetRoot.unmount();
    widgetRoot = null;
  }
  if (widgetContainer) {
    widgetContainer.remove();
    widgetContainer = null;
  }
  console.log('[AxoBot] Widget unmounted');
}

/**
 * Update widget configuration
 */
function updateConfig(newConfig: Partial<WidgetConfig>): void {
  // Store will handle the update
  window.dispatchEvent(new CustomEvent('axobot:config', { detail: newConfig }));
}

/**
 * Open the chat window
 */
function open(): void {
  window.dispatchEvent(new CustomEvent('axobot:open'));
}

/**
 * Close the chat window
 */
function close(): void {
  window.dispatchEvent(new CustomEvent('axobot:close'));
}

// Create global API
const AxoBotWidget = {
  version: VERSION,
  mount: mountWidget,
  unmount: unmountWidget,
  updateConfig,
  open,
  close,
};

// Expose to window
declare global {
  interface Window {
    AxoBot: typeof AxoBotWidget & {
      _opts?: WidgetConfig;
      init: (opts: WidgetConfig) => void;
    };
  }
}

// Initialize from queued config
if (typeof window !== 'undefined') {
  const existingAxoBot = window.AxoBot || {};
  const queuedConfig = existingAxoBot._opts;

  window.AxoBot = {
    ...AxoBotWidget,
    _opts: queuedConfig,
    init: (opts: WidgetConfig) => {
      window.AxoBot._opts = opts;
      // Auto-mount when DOM is ready
      if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', () => mountWidget(opts));
      } else {
        mountWidget(opts);
      }
    },
  };

  // Auto-mount if config was already set
  if (queuedConfig) {
    if (document.readyState === 'loading') {
      document.addEventListener('DOMContentLoaded', () => mountWidget(queuedConfig));
    } else {
      mountWidget(queuedConfig);
    }
  }
}

export default AxoBotWidget;
