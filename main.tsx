import React from 'react';
import ReactDOM from 'react-dom/client';
import { MotionConfig } from 'framer-motion';
import { App } from './App.js';
import { World } from './World.js';
import { BotApp } from './BotApp.js';
import './index.css';
import './theme.css';
import './bleach.css';
import './lobby.css';

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <MotionConfig reducedMotion="user">
      {(window as any).Telegram?.WebApp?.initData ? <BotApp /> : <App />}
      <World />
    </MotionConfig>
  </React.StrictMode>
);
