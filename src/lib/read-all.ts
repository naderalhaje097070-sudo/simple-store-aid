/**
 * Reads a whole list. The API answers with at most `max_rows` rows and does not fail when there
 * are more, so a list is read page by page, and returned only if it is whole and of one moment.
 */

/** The list could not be read whole. Whatever was read is not a list, and no figure comes from it. */
export class IncompleteReadError extends Error {
  override name = "IncompleteReadError";
}

type Listed = { id: string; created_at: string };

/** What this reader uses of a supabase-js query. */
interface ListQuery<Row> extends PromiseLike<{
  data: Row[] | null;
  count: number | null;
  error: unknown;
}> {
  /** Asks for these columns instead. */
  select(columns: string): unknown;
  order(column: string, options: { ascending: boolean }): ListQuery<Row>;
  lte(column: string, value: string): ListQuery<Row>;
  gte(column: string, value: string): ListQuery<Row>;
  or(filters: string): ListQuery<Row>;
  limit(count: number): ListQuery<Row>;
  abortSignal(signal: AbortSignal): ListQuery<Row>;
}

/** How often a list is read before giving up because it kept changing meanwhile. */
const READS = 3;
/** How many of the last changed rows are compared after the last page. */
const LAST_CHANGED = 100;

export async function readAll<
  Changed extends "created_at" | "updated_at",
  Row extends Listed & Record<Changed, string>,
>(list: {
  /** A new query with the columns and filters, and `count: "exact"`. */
  query: () => ListQuery<Row>;
  newestFirst: boolean;
  /** The column that moves when a row changes; `created_at` where rows are never changed. */
  changed: Changed;
  signal: AbortSignal;
}): Promise<Row[]> {
  const ascending = !list.newestFirst;
  const ask = async <Some extends Listed>(query: ListQuery<Some>) => {
    const { data, count, error } = await query
      .order("created_at", { ascending })
      .order("id", { ascending })
      .abortSignal(list.signal);
    if (error) throw error;
    if (!data || count === null || !(count >= data.length))
      throw new IncompleteReadError("The server did not count the rows");
    return { data, count };
  };
  const after = (last: Row) => {
    const at = last.created_at;
    return ascending
      ? list.query().gte("created_at", at).or(`created_at.gt."${at}",id.gt.${last.id}`)
      : list.query().lte("created_at", at).or(`created_at.lt."${at}",id.lt.${last.id}`);
  };

  for (let read = 0; read < READS; read++) {
    // The rows and their count come from one statement: a page that holds every row is a snapshot.
    let page = await ask(list.query());
    let rows = page.data;
    if (page.count === rows.length) return rows;

    while (page.data.length < page.count) {
      if (!page.data.length) throw new IncompleteReadError("The server returned no more rows");
      page = await ask(after(page.data[page.data.length - 1]));
      rows = rows.concat(page.data);
    }
    // The pages are of different moments. They are one list only if nothing changed on the way:
    // the first of the last changed rows is the one read earliest, so a missed change shows there.
    const light = list.query().select(`id,created_at,${list.changed}`) as ListQuery<
      Listed & Record<Changed, string>
    >;
    const now = await ask(light.order(list.changed, { ascending: false }).limit(LAST_CHANGED));
    const seen = new Map(rows.map((row) => [row.id, row[list.changed]]));
    if (
      now.count === rows.length &&
      seen.size === rows.length &&
      now.data.every((row) => seen.get(row.id) === row[list.changed])
    )
      return rows;
  }
  throw new IncompleteReadError("The list kept changing while it was read");
}

type Invoice = { id: string; updated_at: string; lines: { count: number }[] };

/**
 * Reads the lines of an invoice whose own answer was cut. A removed invoice has no lines, and that
 * is a whole list too, so they are its lines only if it is still there, unchanged and as long.
 */
export async function readLines<Line>(
  invoice: Invoice,
  /** Reads the lines as a list. */
  read: () => Promise<Line[]>,
  /** Asks for the invoice again, by its id. */
  again: () => PromiseLike<{ data: Invoice[] | null; error: unknown }>,
): Promise<Line[]> {
  const lines = await read();
  const { data, error } = await again();
  if (error) throw error;
  const now = data?.find((row) => row.id === invoice.id);
  if (
    now?.updated_at !== invoice.updated_at ||
    now.lines[0]?.count !== lines.length ||
    invoice.lines[0]?.count !== lines.length
  )
    throw new IncompleteReadError("The invoice changed while its lines were read");
  return lines;
}
