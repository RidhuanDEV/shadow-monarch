import 'dart:convert';
import 'dart:io';

class Profile {
  const Profile(
    this.id,
    this.email, {
    required this.isActive,
    required this.isLocked,
  });

  final String id;
  final String email;
  final bool isActive;
  final bool isLocked;
}

typedef AuditEntry = ({String actor, String action, String subject});

enum CheckResult { eligible, notAProfile, cannotReceiveMail }

abstract interface class ProfileRepository {
  Future<Profile?> find(File file);
}

abstract interface class AuditLog {
  void record(AuditEntry entry);
}

class JsonFileProfileRepository implements ProfileRepository {
  @override
  Future<Profile?> find(File file) async {
    final text = await file.readAsString();
    final data = jsonDecode(text);

    if (data case {
      'id': String id,
      'email': String email,
      'is_active': bool isActive,
      'is_locked': bool isLocked,
    }) {
      return Profile(id, email, isActive: isActive, isLocked: isLocked);
    }

    return null;
  }
}

class StderrAuditLog implements AuditLog {
  @override
  void record(AuditEntry entry) {
    stderr.writeln('audit $entry');
  }
}

class MailEligibilityService {
  MailEligibilityService(this._profiles, this._audit);

  final ProfileRepository _profiles;
  final AuditLog _audit;

  Future<CheckResult> check(File file, {required String actor}) async {
    final profile = await _profiles.find(file);
    if (profile == null) {
      return CheckResult.notAProfile;
    }

    _audit.record((
      actor: actor,
      action: 'profile.mail.check',
      subject: profile.id,
    ));

    final canReceiveMail =
        profile.isActive && !profile.isLocked && profile.email.contains('@');
    if (!canReceiveMail) {
      return CheckResult.cannotReceiveMail;
    }

    return CheckResult.eligible;
  }
}

Future<void> main(List<String> args) async {
  exitCode = await run(args);
}

Future<int> run(List<String> args) async {
  if (args.length != 2 || args[0] != 'check') {
    stderr.writeln('usage: profile check <file>');
    return 2;
  }

  final service = MailEligibilityService(
    JsonFileProfileRepository(),
    StderrAuditLog(),
  );
  final result = await service.check(File(args[1]), actor: 'cli');

  if (result != CheckResult.eligible) {
    stderr.writeln('${args[1]}: ${result.name}');
    return 1;
  }

  return 0;
}
