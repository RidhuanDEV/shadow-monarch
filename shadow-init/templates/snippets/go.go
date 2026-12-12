package main

import (
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"strings"
)

type Profile struct {
	ID       string `json:"id"`
	Email    string `json:"email"`
	IsActive bool   `json:"is_active"`
	IsLocked bool   `json:"is_locked"`
}

type AuditEntry struct {
	Actor   string `json:"actor"`
	Action  string `json:"action"`
	Subject string `json:"subject"`
}

// ProfileRepository and AuditLog are defined where they are consumed.
type ProfileRepository interface {
	Find(path string) (Profile, error)
}

type AuditLog interface {
	Record(entry AuditEntry) error
}

var errCannotReceiveMail = errors.New("cannot receive mail")

type JSONFileProfileRepository struct{}

func (JSONFileProfileRepository) Find(path string) (Profile, error) {
	data, err := os.ReadFile(path)
	if err != nil {
		return Profile{}, fmt.Errorf("read profile: %w", err)
	}

	var profile Profile
	if err := json.Unmarshal(data, &profile); err != nil {
		return Profile{}, fmt.Errorf("parse profile: %w", err)
	}

	return profile, nil
}

type StderrAuditLog struct{}

func (StderrAuditLog) Record(entry AuditEntry) error {
	return json.NewEncoder(os.Stderr).Encode(entry)
}

type MailEligibilityService struct {
	profiles ProfileRepository
	audit    AuditLog
}

func NewMailEligibilityService(
	profiles ProfileRepository,
	audit AuditLog,
) *MailEligibilityService {
	return &MailEligibilityService{profiles: profiles, audit: audit}
}

func (s *MailEligibilityService) Check(path, actor string) error {
	profile, err := s.profiles.Find(path)
	if err != nil {
		return err
	}

	err = s.audit.Record(AuditEntry{
		Actor:   actor,
		Action:  "profile.mail.check",
		Subject: profile.ID,
	})
	if err != nil {
		return fmt.Errorf("record audit: %w", err)
	}

	canReceiveMail := profile.IsActive &&
		!profile.IsLocked &&
		strings.Contains(profile.Email, "@")
	if !canReceiveMail {
		return errCannotReceiveMail
	}

	return nil
}

func main() {
	os.Exit(run(os.Args[1:]))
}

func run(args []string) int {
	if len(args) != 2 || args[0] != "check" {
		fmt.Fprintln(os.Stderr, "usage: profile check <file>")
		return 2
	}

	service := NewMailEligibilityService(
		JSONFileProfileRepository{},
		StderrAuditLog{},
	)
	if err := service.Check(args[1], "cli"); err != nil {
		fmt.Fprintf(os.Stderr, "%s: %v\n", args[1], err)
		return 1
	}

	return 0
}
