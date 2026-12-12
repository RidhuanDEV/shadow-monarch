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

var errCannotReceiveMail = errors.New("cannot receive mail")

func main() {
	os.Exit(run(os.Args[1:]))
}

func run(args []string) int {
	if len(args) == 2 && args[0] == "check" {
		return reportCheck(args[1])
	}

	fmt.Fprintln(os.Stderr, "usage: profile check <file>")
	return 2
}

func reportCheck(path string) int {
	if err := checkProfileFile(path); err != nil {
		fmt.Fprintf(os.Stderr, "%s: %v\n", path, err)
		return 1
	}

	return 0
}

func checkProfileFile(path string) error {
	data, err := os.ReadFile(path)
	if err != nil {
		return fmt.Errorf("read profile: %w", err)
	}

	var profile Profile
	if err := json.Unmarshal(data, &profile); err != nil {
		return fmt.Errorf("parse profile: %w", err)
	}

	canReceiveMail := profile.IsActive && !profile.IsLocked && strings.Contains(profile.Email, "@")
	if !canReceiveMail {
		return errCannotReceiveMail
	}

	return nil
}
