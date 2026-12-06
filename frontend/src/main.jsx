import React from 'react';
import { createRoot } from 'react-dom/client';
import App from './App';
import './index.css';

// Mount the React application and enable StrictMode for additional development checks.
createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
