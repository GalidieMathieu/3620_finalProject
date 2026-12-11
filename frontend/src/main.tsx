import React from 'react';
import { createRoot } from 'react-dom/client';
import App from './Routes';
import '@fontsource-variable/manrope';
import '@fontsource-variable/dm-sans';

async function start() {
  const Component = import.meta.env.DEV && window.location.pathname === '/__components'
    ? (await import('./dev/ComponentGallery')).default : App;
  createRoot(document.getElementById('root')!).render(<React.StrictMode><Component/></React.StrictMode>);
}
void start();
