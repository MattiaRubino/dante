import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { useState } from 'react';
import { afterEach, describe, expect, it } from 'vitest';

import { MusicToggle } from './music-toggle';

function Host() {
  const [listening, setListening] = useState(false);
  return (
    <MusicToggle
      listening={listening}
      listenLabel="Ascolta musica"
      stopLabel="Ferma musica"
      onToggle={() => setListening((value) => !value)}
    />
  );
}

afterEach(cleanup);

describe('Music button', () => {
  it('names the action it will perform, and swaps it when pressed', () => {
    render(<Host />);
    fireEvent.click(screen.getByRole('button', { name: 'Ascolta musica' }));
    expect(screen.queryByRole('button', { name: 'Ascolta musica' })).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: 'Ferma musica' }));
    expect(screen.getByRole('button', { name: 'Ascolta musica' })).toBeTruthy();
  });
});
