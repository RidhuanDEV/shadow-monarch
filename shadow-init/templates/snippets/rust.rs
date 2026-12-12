use std::fmt;
use std::fs;
use std::process::ExitCode;

struct Profile {
    id: String,
    email: String,
    is_active: bool,
    is_locked: bool,
}

struct AuditEntry<'a> {
    actor: &'a str,
    action: &'a str,
    subject: &'a str,
}

enum CheckError {
    Read(std::io::Error),
    Parse(String),
    CannotReceiveMail(String),
}

impl fmt::Display for CheckError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Read(error) => write!(f, "read profile: {error}"),
            Self::Parse(line) => write!(f, "not a profile: {line}"),
            Self::CannotReceiveMail(id) => {
                write!(f, "{id}: cannot receive mail")
            }
        }
    }
}

trait ProfileRepository {
    fn find(&self, path: &str) -> Result<Profile, CheckError>;
}

trait AuditLog {
    fn record(&self, entry: &AuditEntry<'_>);
}

/// One profile per line: `id,email,is_active,is_locked`.
struct CsvFileProfileRepository;

impl ProfileRepository for CsvFileProfileRepository {
    fn find(&self, path: &str) -> Result<Profile, CheckError> {
        let text = fs::read_to_string(path).map_err(CheckError::Read)?;
        let line = text.trim();
        let invalid = || CheckError::Parse(line.to_owned());

        let fields: Vec<&str> = line.split(',').collect();
        let [id, email, is_active, is_locked] = fields[..] else {
            return Err(invalid());
        };

        Ok(Profile {
            id: id.to_owned(),
            email: email.to_owned(),
            is_active: is_active.parse().map_err(|_| invalid())?,
            is_locked: is_locked.parse().map_err(|_| invalid())?,
        })
    }
}

struct StderrAuditLog;

impl AuditLog for StderrAuditLog {
    fn record(&self, entry: &AuditEntry<'_>) {
        eprintln!(
            "audit actor={} action={} subject={}",
            entry.actor, entry.action, entry.subject,
        );
    }
}

struct MailEligibilityService<R, A> {
    profiles: R,
    audit: A,
}

impl<R: ProfileRepository, A: AuditLog> MailEligibilityService<R, A> {
    fn new(profiles: R, audit: A) -> Self {
        Self { profiles, audit }
    }

    fn check(&self, path: &str, actor: &str) -> Result<(), CheckError> {
        let profile = self.profiles.find(path)?;

        self.audit.record(&AuditEntry {
            actor,
            action: "profile.mail.check",
            subject: &profile.id,
        });

        let can_receive_mail = profile.is_active
            && !profile.is_locked
            && profile.email.contains('@');
        if !can_receive_mail {
            return Err(CheckError::CannotReceiveMail(profile.id));
        }

        Ok(())
    }
}

fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let [command, path] = args.as_slice() else {
        return usage();
    };
    if command != "check" {
        return usage();
    }

    let service =
        MailEligibilityService::new(CsvFileProfileRepository, StderrAuditLog);
    let Err(error) = service.check(path, "cli") else {
        return ExitCode::SUCCESS;
    };

    eprintln!("{path}: {error}");
    ExitCode::FAILURE
}

fn usage() -> ExitCode {
    eprintln!("usage: profile check <file>");
    ExitCode::from(2)
}
