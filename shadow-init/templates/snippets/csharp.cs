using System.Text.Json;

public sealed record Profile(
    string Id,
    string Email,
    bool IsActive,
    bool IsLocked);

public sealed record AuditEntry(string Actor, string Action, string Subject);

public enum CheckResult { Eligible, NotAProfile, CannotReceiveMail }

public interface IProfileRepository
{
    Task<Profile?> FindAsync(string path, CancellationToken cancellationToken);
}

public interface IAuditLog
{
    void Record(AuditEntry entry);
}

public sealed class JsonFileProfileRepository : IProfileRepository
{
    public async Task<Profile?> FindAsync(
        string path,
        CancellationToken cancellationToken)
    {
        string json = await File.ReadAllTextAsync(path, cancellationToken);

        return JsonSerializer.Deserialize<Profile>(json);
    }
}

public sealed class StderrAuditLog : IAuditLog
{
    public void Record(AuditEntry entry)
    {
        Console.Error.WriteLine($"audit {entry}");
    }
}

public sealed class MailEligibilityService
{
    private readonly IProfileRepository _profiles;
    private readonly IAuditLog _audit;

    public MailEligibilityService(
        IProfileRepository profiles,
        IAuditLog audit)
    {
        _profiles = profiles;
        _audit = audit;
    }

    public async Task<CheckResult> CheckAsync(
        string path,
        string actor,
        CancellationToken cancellationToken)
    {
        Profile? profile = await _profiles.FindAsync(path, cancellationToken);
        if (profile is null)
        {
            return CheckResult.NotAProfile;
        }

        _audit.Record(new AuditEntry(
            Actor: actor,
            Action: "profile.mail.check",
            Subject: profile.Id));

        bool canReceiveMail = profile.IsActive
            && !profile.IsLocked
            && profile.Email.Contains('@');
        if (!canReceiveMail)
        {
            return CheckResult.CannotReceiveMail;
        }

        return CheckResult.Eligible;
    }
}

public static class Program
{
    public static async Task<int> Main(string[] args)
    {
        if (args is not ["check", var path])
        {
            Console.Error.WriteLine("usage: profile check <file>");
            return 2;
        }

        var service = new MailEligibilityService(
            new JsonFileProfileRepository(),
            new StderrAuditLog());
        CheckResult result = await service.CheckAsync(
            path,
            actor: "cli",
            CancellationToken.None);

        if (result != CheckResult.Eligible)
        {
            Console.Error.WriteLine($"{path}: {result}");
            return 1;
        }

        return 0;
    }
}
