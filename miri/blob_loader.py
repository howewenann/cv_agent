
import os
from pathlib import Path


def get_kb_directory(destination_dir: str | None = None) -> str:
    """
    Return the knowledge-base directory used by DeepAgents.

    Local development reads the existing knowledge_base folder.
    On Vercel, download the private Blob files once when this
    Python instance initialises.
    """

    if not os.getenv("VERCEL") and destination_dir is None:
        return "./knowledge_base"

    from vercel.blob import sync as blob

    prefix = "knowledge_base/"

    # Use a disposable directory during testing; Vercel uses /tmp by default.
    kb_dir = Path(destination_dir) if destination_dir else Path("/tmp/knowledge_base")

    count = 0

    # query_blobs includes files in nested folders and handles
    # pagination automatically.
    for item in blob.query_blobs(prefix=prefix):
        relative_path = Path(item.pathname.removeprefix(prefix))

        # Only restore files inside the KB directory.
        # Blob object names should never become arbitrary local paths.
        if (
            relative_path.is_absolute()
            or ".." in relative_path.parts
            or not relative_path.parts
            or relative_path == Path(".")
        ):
            raise ValueError(f"Invalid KB pathname: {item.pathname}")

        destination = kb_dir / relative_path
        destination.parent.mkdir(parents=True, exist_ok=True)

        # Private downloads use the project's Blob credentials.
        result = blob.get_blob(item.pathname, access="private")
        destination.write_bytes(result.body)
        count += 1

    # A missing or empty Blob KB must not silently produce
    # an agent that has no knowledge documents.
    if count == 0:
        raise RuntimeError("No knowledge-base files found in Vercel Blob")

    print(f"[MIRI] Loaded {count} knowledge-base files from Blob")
    return str(kb_dir)
