"""Factor existing publication lines into a private shared owner function.
No change to previous commit_archive_image phase checks or public behavior."""
def extend(ws):
 p=ws/'virtual/joint.blood';s=p.read_text()
 old=''' if (try std.sys.Fs.write_durable(path,b.clone(),std.os.SyncMode.Stable)) is .Err{return .Err(.CommitUnknown)}
 let .Ok(actual)=archive_image_read(path) else{return .Err(.CommitUnknown)};if actual!=b{return .Err(.CommitUnknown)};decode_archive_image(actual)
}'''
 assert s.count(old)==1
 helper=''' archive_publish_verified_bytes(path,b)
}
// Existing writer's exact stable publication/readback, shared only by
// same-owner forward and explicitly bound archival rollback paths.
priv fn archive_publish_verified_bytes(path:str,b:Vec<u8>)->Result<ArchiveTypedImage,ArchiveImageError> needs {std.sys.Fs}{
'''+old
 p.write_text(s.replace(old,helper))
