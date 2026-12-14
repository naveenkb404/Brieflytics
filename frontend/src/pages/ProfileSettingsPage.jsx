import React, { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  User,
  Mail,
  Camera,
  Trash2,
  Save,
  RotateCcw,
  LogOut,
  ShieldCheck,
  AlertCircle,
  Loader2,
} from 'lucide-react';
import { PageHeader, GlassCard, Input, Button, Badge, ThemeToggle } from '../components/ui';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';

const ALLOWED_IMAGE_TYPES = new Set(['image/png', 'image/jpeg', 'image/webp']);
const MAX_AVATAR_BYTES = 512 * 1024;

function ProfileDetailsForm({ user, isDemoSession, isGoogleUser, updateProfile, showToast }) {
  const [name, setName] = useState(user?.name || '');
  const [savingProfile, setSavingProfile] = useState(false);
  const [profileError, setProfileError] = useState('');

  const hasProfileChanges = !isDemoSession && name.trim() !== (user?.name || '');

  const handleCancelProfile = () => {
    setName(user?.name || '');
    setProfileError('');
  };

  const handleSaveProfile = async (e) => {
    e.preventDefault();
    if (savingProfile || !hasProfileChanges || isDemoSession) return;
    setProfileError('');

    const trimmedName = name.trim();
    if (trimmedName.length < 2) {
      setProfileError('Display name must be at least 2 characters.');
      return;
    }

    setSavingProfile(true);
    try {
      await updateProfile({ name: trimmedName });
      showToast('Profile settings saved to PostgreSQL.', 'success');
    } catch (err) {
      setProfileError(err.message || 'Failed to save profile changes.');
    } finally {
      setSavingProfile(false);
    }
  };

  return (
    <GlassCard className="lg:col-span-7 space-y-5">
      <div>
        <h2 className="text-base font-semibold text-white">Profile Details</h2>
        <p className="mt-1 text-xs text-slate-400">
          Updates are saved directly to your BriefReady account in PostgreSQL.
        </p>
      </div>

      {profileError && (
        <div
          role="alert"
          className="flex items-start gap-2 rounded-xl border border-rose-500/35 bg-rose-500/10 p-3 text-xs text-rose-200"
        >
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-400" />
          <span>{profileError}</span>
        </div>
      )}

      <form onSubmit={handleSaveProfile} className="space-y-4">
        <Input
          label="Display Name"
          type="text"
          icon={User}
          value={name}
          onChange={(e) => setName(e.target.value)}
          minLength={2}
          maxLength={120}
          disabled={savingProfile || isDemoSession}
          required
        />

        <Input
          label="Email Address"
          type="email"
          icon={Mail}
          value={user?.email || ''}
          disabled
          readOnly
        />

        <p className="flex items-center gap-1.5 text-xs text-slate-400">
          <ShieldCheck className="h-3.5 w-3.5 shrink-0 text-indigo-400" />
          <span>
            {isDemoSession
              ? 'Profile editing is disabled for the shared Judge Demo account.'
              : isGoogleUser
              ? 'Your email is managed by Google Sign-In and cannot be changed here.'
              : 'Email address changes require inbox verification (not yet enabled on this server).'}
          </span>
        </p>

        <div className="flex flex-wrap items-center justify-end gap-3 pt-2">
          <Button
            type="button"
            variant="ghost"
            size="sm"
            icon={RotateCcw}
            disabled={savingProfile || !hasProfileChanges}
            onClick={handleCancelProfile}
          >
            Cancel
          </Button>
          <Button
            type="submit"
            variant="primary"
            size="sm"
            icon={savingProfile ? Loader2 : Save}
            disabled={savingProfile || !hasProfileChanges}
            className={savingProfile ? '[&_svg:first-child]:animate-spin' : ''}
          >
            {savingProfile ? 'Saving...' : 'Save Changes'}
          </Button>
        </div>
      </form>
    </GlassCard>
  );
}

export function ProfileSettingsPage() {
  const {
    user,
    isDemoSession,
    updateProfile,
    uploadAvatar,
    removeAvatar,
    logout,
  } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();
  const fileInputRef = useRef(null);

  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState('');
  const [uploadingAvatar, setUploadingAvatar] = useState(false);
  const [avatarError, setAvatarError] = useState('');
  const [loggingOut, setLoggingOut] = useState(false);

  const isGoogleUser = user?.auth_provider === 'google';

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  const initials = (user?.name || 'BR')
    .split(' ')
    .map((part) => part[0])
    .join('')
    .slice(0, 2)
    .toUpperCase();

  const handleFileSelect = (e) => {
    if (isDemoSession) return;
    setAvatarError('');
    const file = e.target.files?.[0];
    if (!file) return;

    if (!ALLOWED_IMAGE_TYPES.has(file.type)) {
      setAvatarError('Only PNG, JPEG, and WebP images are supported.');
      e.target.value = '';
      return;
    }
    if (file.size > MAX_AVATAR_BYTES) {
      setAvatarError('Profile photo must be 512 KB or smaller.');
      e.target.value = '';
      return;
    }

    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setSelectedFile(file);
    setPreviewUrl(URL.createObjectURL(file));
  };

  const handleUploadAvatar = async () => {
    if (!selectedFile || uploadingAvatar || isDemoSession) return;
    setAvatarError('');
    setUploadingAvatar(true);
    try {
      await uploadAvatar(selectedFile);
      if (previewUrl) URL.revokeObjectURL(previewUrl);
      setPreviewUrl('');
      setSelectedFile(null);
      if (fileInputRef.current) fileInputRef.current.value = '';
      showToast('Profile photo updated.', 'success');
    } catch (err) {
      setAvatarError(err.message || 'Failed to upload profile photo.');
    } finally {
      setUploadingAvatar(false);
    }
  };

  const handleRemoveAvatar = async () => {
    if (uploadingAvatar || isDemoSession) return;
    setAvatarError('');
    if (selectedFile) {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
      setPreviewUrl('');
      setSelectedFile(null);
      if (fileInputRef.current) fileInputRef.current.value = '';
      return;
    }
    if (!user?.avatar_url) return;
    setUploadingAvatar(true);
    try {
      await removeAvatar();
      showToast('Profile photo removed.', 'info');
    } catch (err) {
      setAvatarError(err.message || 'Failed to remove profile photo.');
    } finally {
      setUploadingAvatar(false);
    }
  };

  const handleLogout = async () => {
    if (loggingOut) return;
    setLoggingOut(true);
    try {
      await logout();
      showToast('You have been signed out.', 'info');
      navigate('/signin', { replace: true });
    } finally {
      setLoggingOut(false);
    }
  };

  const displayedAvatar = previewUrl || user?.avatar_url || '';

  return (
    <div className="space-y-8">
      <PageHeader
        eyebrow="Account"
        title="Profile & Settings"
        description="Manage your profile photo, display name, appearance, and active session."
      />

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Profile Photo Card */}
        <GlassCard className="lg:col-span-5 space-y-5">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold text-white">Profile Photo</h2>
            <Badge variant={isGoogleUser ? 'indigo' : isDemoSession ? 'amber' : 'cyan'}>
              {isDemoSession
                ? 'Judge Demo'
                : isGoogleUser
                ? 'Google Account'
                : 'Email & Password'}
            </Badge>
          </div>

          <div className="flex items-center gap-4">
            {displayedAvatar ? (
              <img
                src={displayedAvatar}
                alt={user?.name || 'Profile photo'}
                className="h-20 w-20 shrink-0 rounded-2xl object-cover ring-2 ring-cyan-400/30"
              />
            ) : (
              <div className="flex h-20 w-20 shrink-0 items-center justify-center rounded-2xl bg-gradient-to-br from-cyan-400 to-indigo-500 text-xl font-bold text-slate-950">
                {initials}
              </div>
            )}

            <div className="min-w-0 space-y-1">
              <p className="truncate text-sm font-semibold text-white">{user?.name}</p>
              <p className="truncate text-xs text-slate-400">{user?.email}</p>
              <p className="text-[11px] text-slate-500">
                PNG, JPEG, or WebP up to 512 KB.
              </p>
            </div>
          </div>

          {avatarError && (
            <div
              role="alert"
              className="flex items-start gap-2 rounded-xl border border-rose-500/35 bg-rose-500/10 p-3 text-xs text-rose-200"
            >
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-400" />
              <span>{avatarError}</span>
            </div>
          )}

          <input
            ref={fileInputRef}
            type="file"
            accept="image/png,image/jpeg,image/webp"
            onChange={handleFileSelect}
            aria-label="Choose profile photo"
            className="hidden"
          />

          <div className="flex flex-wrap gap-2.5">
            <Button
              type="button"
              variant="secondary"
              size="sm"
              icon={Camera}
              disabled={uploadingAvatar || isDemoSession}
              onClick={() => fileInputRef.current?.click()}
            >
              Choose Photo
            </Button>

            {selectedFile && !isDemoSession && (
              <Button
                type="button"
                variant="primary"
                size="sm"
                icon={uploadingAvatar ? Loader2 : Save}
                disabled={uploadingAvatar}
                onClick={handleUploadAvatar}
                className={uploadingAvatar ? '[&_svg:first-child]:animate-spin' : ''}
              >
                {uploadingAvatar ? 'Uploading...' : 'Save Photo'}
              </Button>
            )}

            {(selectedFile || user?.avatar_url) && !isDemoSession && (
              <Button
                type="button"
                variant="ghost"
                size="sm"
                icon={Trash2}
                disabled={uploadingAvatar}
                onClick={handleRemoveAvatar}
              >
                {selectedFile ? 'Discard Preview' : 'Remove Photo'}
              </Button>
            )}
          </div>
        </GlassCard>

        <ProfileDetailsForm
          key={`${user?.id || 'anon'}:${user?.name || ''}:${user?.email || ''}`}
          user={user}
          isDemoSession={isDemoSession}
          isGoogleUser={isGoogleUser}
          updateProfile={updateProfile}
          showToast={showToast}
        />
      </div>

      {/* Account Settings & Logout */}
      <GlassCard className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div className="space-y-1">
          <h2 className="text-base font-semibold text-white">Account Settings &amp; Session</h2>
          <p className="text-xs text-slate-400">
            Switch between Dark and Light themes or sign out of your authenticated session.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <ThemeToggle />
          <Button
            type="button"
            variant="danger"
            size="sm"
            icon={loggingOut ? Loader2 : LogOut}
            disabled={loggingOut}
            onClick={handleLogout}
            className={loggingOut ? '[&_svg:first-child]:animate-spin' : ''}
          >
            {loggingOut ? 'Signing Out...' : 'Log Out'}
          </Button>
        </div>
      </GlassCard>
    </div>
  );
}
