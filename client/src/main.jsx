import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import App from './App.jsx';
import './index.css';

// On app startup, read the saved token from localStorage so the user
// doesn't have to sign in again on every Telegram Mini App launch.
const savedToken = typeof localStorage !== 'undefined'
  ? localStorage.getItem('uniLinkToken')
  : null;

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <App initialToken={savedToken} />
  </StrictMode>
);
