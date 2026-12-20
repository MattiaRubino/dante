export type ChatSession = Readonly<{
  account_ref: string;
  auth_session_ref: string;
  csrf_token: string;
}>;
export type SurfaceProps = {
  collapsed: boolean;
  wide: boolean;
  session: ChatSession | undefined;
  onToggleCollapsed: () => void;
  onResize: () => void;
};
