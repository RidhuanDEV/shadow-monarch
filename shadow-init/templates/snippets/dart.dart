import 'dart:convert';
import 'dart:io';

class Profile {
  const Profile(this.id, this.email, {required this.isActive, required this.isLocked});

  final String id;
  final String email;
  final bool isActive;
  final bool isLocked;
}

Future<void> main(List<String> args) async {
  exitCode = await run(args);
}

Future<int> run(List<String> args) async {
  if (args.length == 2 && args[0] == 'check') {
    return checkProfileFile(File(args[1]));
  }

  stderr.writeln('usage: profile check <file>');
  return 2;
}

Future<int> checkProfileFile(File file) async {
  final text = await file.readAsString();
  final profile = parseProfile(jsonDecode(text));

  if (profile == null) {
    stderr.writeln('${file.path}: not a profile');
    return 1;
  }

  final canReceiveMail = profile.isActive && !profile.isLocked && profile.email.contains('@');
  if (!canReceiveMail) {
    stderr.writeln('${profile.id}: cannot receive mail');
    return 1;
  }

  return 0;
}

Profile? parseProfile(Object? data) {
  if (data case {'id': String id, 'email': String email, 'is_active': bool isActive, 'is_locked': bool isLocked}) {
    return Profile(id, email, isActive: isActive, isLocked: isLocked);
  }

  return null;
}
