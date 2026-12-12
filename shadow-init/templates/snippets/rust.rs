use std::fmt;
use std::fs;
use std::process::ExitCode;

struct Profile {
    id: String,
    email: String,
    is_active: bool,
    is_locked: bool,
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
            Self::CannotReceiveMail(id) => write!(f, "{id}: cannot receive mail"),
        }
    }
}

fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();

    match args.as_slice() {
        [command, path] if command == "check" => report_check(path),
        _ => {
            eprintln!("usage: profile check <file>");
            ExitCode::from(2)
        }
    }
}

fn report_check(path: &str) -> ExitCode {
    let Err(error) = check_profile_file(path) else {
        return ExitCode::SUCCESS;
    };

    eprintln!("{path}: {error}");
    ExitCode::FAILURE
}

fn check_profile_file(path: &str) -> Result<(), CheckError> {
    let text = fs::read_to_string(path).map_err(CheckError::Read)?;
    let profile = parse_profile(text.trim())?;

    let can_receive_mail = profile.is_active && !profile.is_locked && profile.email.contains('@');
    if !can_receive_mail {
        return Err(CheckError::CannotReceiveMail(profile.id));
    }

    Ok(())
}

/// One profile per line: `id,email,is_active,is_locked`.
fn parse_profile(line: &str) -> Result<Profile, CheckError> {
    let invalid = || CheckError::Parse(line.to_owned());
    let [id, email, is_active, is_locked] = line.split(',').collect::<Vec<_>>()[..] else {
        return Err(invalid());
    };

    let is_active = is_active.parse().map_err(|_| invalid())?;
    let is_locked = is_locked.parse().map_err(|_| invalid())?;

    Ok(Profile { id: id.to_owned(), email: email.to_owned(), is_active, is_locked })
}
