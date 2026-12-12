<?php

declare(strict_types=1);

final readonly class Profile
{
    public function __construct(
        public string $id,
        public string $email,
        public bool $isActive,
        public bool $isLocked,
    ) {
    }
}

enum CheckResult
{
    case Eligible;
    case NotAProfile;
    case CannotReceiveMail;
}

interface ProfileRepository
{
    public function find(string $path): ?Profile;
}

interface AuditLog
{
    /** @param array{actor: string, action: string, subject: string} $entry */
    public function record(array $entry): void;
}

final class JsonFileProfileRepository implements ProfileRepository
{
    public function find(string $path): ?Profile
    {
        $json = file_get_contents($path);
        if ($json === false) {
            return null;
        }

        $data = json_decode($json, true);
        if (!is_array($data)) {
            return null;
        }

        $hasIdentity = is_string($data['id'] ?? null)
            && is_string($data['email'] ?? null);
        $hasFlags = is_bool($data['is_active'] ?? null)
            && is_bool($data['is_locked'] ?? null);
        if (!$hasIdentity || !$hasFlags) {
            return null;
        }

        return new Profile(
            id: $data['id'],
            email: $data['email'],
            isActive: $data['is_active'],
            isLocked: $data['is_locked'],
        );
    }
}

final class StderrAuditLog implements AuditLog
{
    public function record(array $entry): void
    {
        fwrite(STDERR, 'audit ' . json_encode($entry) . "\n");
    }
}

final readonly class MailEligibilityService
{
    public function __construct(
        private ProfileRepository $profiles,
        private AuditLog $audit,
    ) {
    }

    public function check(string $path, string $actor): CheckResult
    {
        $profile = $this->profiles->find($path);
        if ($profile === null) {
            return CheckResult::NotAProfile;
        }

        $this->audit->record([
            'actor' => $actor,
            'action' => 'profile.mail.check',
            'subject' => $profile->id,
        ]);

        $canReceiveMail = $profile->isActive
            && !$profile->isLocked
            && str_contains($profile->email, '@');
        if (!$canReceiveMail) {
            return CheckResult::CannotReceiveMail;
        }

        return CheckResult::Eligible;
    }
}

function main(array $argv): int
{
    if (count($argv) !== 3 || $argv[1] !== 'check') {
        fwrite(STDERR, "usage: profile check <file>\n");
        return 2;
    }

    $service = new MailEligibilityService(
        new JsonFileProfileRepository(),
        new StderrAuditLog(),
    );
    $result = $service->check($argv[2], actor: 'cli');

    if ($result !== CheckResult::Eligible) {
        fwrite(STDERR, "{$argv[2]}: {$result->name}\n");
        return 1;
    }

    return 0;
}

exit(main($argv));
