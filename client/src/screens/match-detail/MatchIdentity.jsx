import { Avatar } from '../../components/ui/Avatar.jsx';

export function MatchIdentity({ match }) {
  return (
<section className="flex flex-col items-center text-center space-y-space-sm">
          <div className="relative flex items-center justify-center">
            <div className="absolute inset-0 rounded-full bg-primary-fixed-dim/40 blur-xl scale-110 pointer-events-none" />
            <Avatar
              emoji={match.emoji}
              imageUrl={match.photoUrl}
              gradient="from-surface-container-highest via-surface-container-low to-secondary-fixed"
              size="xl"
              verified
              label={`${match.nickname} avatar`}
              className="shadow-[0_8px_24px_rgba(139,124,246,0.18)]"
            />
          </div>

          <div className="pt-space-xs flex items-center gap-1.5 justify-center">
            <h1 className="font-headline-lg text-headline-lg text-on-surface tracking-tight">
              {match.nickname}
            </h1>
            <span className="text-secondary-container select-none text-[20px] drop-shadow-sm">
              ✨
            </span>
          </div>

          <div className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-surface-container-high shadow-sm">
            <span className="w-2 h-2 rounded-full bg-tertiary-container animate-pulse" />
            <span className="font-label-md text-label-md text-primary font-bold">
              {match.matchedLabel || 'Matched today'}
            </span>
          </div>
        </section>
  );
}
