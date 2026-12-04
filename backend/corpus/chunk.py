import textwrap

CHUNK_SIZE = 1200
MIN_SIZE = 300


def split(text: str, size: int = CHUNK_SIZE, min_size: int = MIN_SIZE) -> list[str]:
    chunks: list[str] = []
    heading, lines, length = "", [], 0

    # 1
    def close() -> None:
        nonlocal lines, length
        if lines:
            starts_with_heading = lines[0].startswith("#")
            chunks.append(
                "\n".join(
                    lines if starts_with_heading or not heading else [heading, *lines]
                )
            )
        lines, length = [], 0

    for line in text.splitlines():
        if line.startswith("#"):
            # 2
            if length >= min_size:
                close()
            heading = line
            lines.append(line)
            continue
        # 3
        for piece in textwrap.wrap(line, size):
            if length + len(piece) > size:
                close()
            lines.append(piece)
            length += len(piece)
    close()
    return chunks
