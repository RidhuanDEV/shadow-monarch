using System.Text.Json;

public sealed record Profile(string Id, string Email, bool IsActive, bool IsLocked);

public static class ProfileCheck
{
    public static async Task<int> Main(string[] args)
    {
        if (args is ["check", var path])
        {
            return await CheckProfileFileAsync(path, CancellationToken.None);
        }

        Console.Error.WriteLine("usage: profile check <file>");
        return 2;
    }

    private static async Task<int> CheckProfileFileAsync(string path, CancellationToken cancellationToken)
    {
        string json = await File.ReadAllTextAsync(path, cancellationToken);
        Profile? profile = JsonSerializer.Deserialize<Profile>(json);

        if (profile is null)
        {
            Console.Error.WriteLine($"{path}: not a profile");
            return 1;
        }

        bool canReceiveMail = profile.IsActive && !profile.IsLocked && profile.Email.Contains('@');
        if (!canReceiveMail)
        {
            Console.Error.WriteLine($"{profile.Id}: cannot receive mail");
            return 1;
        }

        return 0;
    }
}
