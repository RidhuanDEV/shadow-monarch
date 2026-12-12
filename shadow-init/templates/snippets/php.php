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

function main(array $argv): int
{
    if (count($argv) === 3 && $argv[1] === 'check') {
        return checkProfileFile($argv[2]);
    }

    fwrite(STDERR, "usage: profile check <file>\n");
    return 2;
}

function checkProfileFile(string $path): int
{
    $json = file_get_contents($path);
    $profile = $json === false ? null : parseProfile(json_decode($json, true));

    if ($profile === null) {
        fwrite(STDERR, "{$path}: not a profile\n");
        return 1;
    }

    $canReceiveMail = $profile->isActive && !$profile->isLocked && str_contains($profile->email, '@');
    if (!$canReceiveMail) {
        fwrite(STDERR, "{$profile->id}: cannot receive mail\n");
        return 1;
    }

    return 0;
}

function parseProfile(mixed $data): ?Profile
{
    if (!is_array($data)) {
        return null;
    }

    $hasIdentity = is_string($data['id'] ?? null) && is_string($data['email'] ?? null);
    $hasFlags = is_bool($data['is_active'] ?? null) && is_bool($data['is_locked'] ?? null);
    if (!$hasIdentity || !$hasFlags) {
        return null;
    }

    return new Profile($data['id'], $data['email'], $data['is_active'], $data['is_locked']);
}

exit(main($argv));
