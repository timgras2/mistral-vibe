//! The `collapse_home` path abbreviation across platforms.

use vibe_rs::utils::paths::collapse_home_with;

#[test]
fn collapse_home_posix_abbreviates_under_home() {
    assert_eq!(
        collapse_home_with("/home/ana/project", Some("/home/ana"), false),
        "~/project"
    );
    assert_eq!(
        collapse_home_with("/home/ana", Some("/home/ana"), false),
        "~"
    );
    // A sibling sharing the string prefix is not under home.
    assert_eq!(
        collapse_home_with("/home/anarchy", Some("/home/ana"), false),
        "/home/anarchy"
    );
    assert_eq!(
        collapse_home_with("/etc/passwd", Some("/home/ana"), false),
        "/etc/passwd"
    );
    // A backslash is a filename character on POSIX, not a separator.
    assert_eq!(
        collapse_home_with("/home/ana\\x", Some("/home/ana"), false),
        "/home/ana\\x"
    );
}

#[test]
fn collapse_home_windows_accepts_userprofile_and_both_separators() {
    // No $HOME on Windows: the home comes from USERPROFILE.
    assert_eq!(
        collapse_home_with("C:\\Users\\Ana\\project", Some("C:\\Users\\Ana"), true),
        "~/project"
    );
    // Mixed separators, and a case-differing drive letter, still match.
    assert_eq!(
        collapse_home_with("c:/users/ana/project", Some("C:\\Users\\Ana"), true),
        "~/project"
    );
    assert_eq!(
        collapse_home_with("C:\\Users\\Ana", Some("C:\\Users\\Ana"), true),
        "~"
    );
    assert_eq!(
        collapse_home_with("C:\\Users\\Anarchy", Some("C:\\Users\\Ana"), true),
        "C:\\Users\\Anarchy"
    );
    assert_eq!(
        collapse_home_with("D:\\work", Some("C:\\Users\\Ana"), true),
        "D:\\work"
    );
}

#[test]
fn collapse_home_without_home_returns_the_path() {
    assert_eq!(collapse_home_with("/home/ana", None, false), "/home/ana");
    assert_eq!(
        collapse_home_with("/home/ana", Some(""), false),
        "/home/ana"
    );
}
