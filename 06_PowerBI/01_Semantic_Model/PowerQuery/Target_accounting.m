let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_target_accounting.csv"), [Delimiter=",", Columns=7, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Department", type text}, {"Eligible", Int64.Type}, {"Historical_eligible", Int64.Type}, {"Historical_outcome_after_cutoff", Int64.Type}, {"Missing_completion", Int64.Type}, {"Historical_missing_or_invalid", Int64.Type}, {"Invalid", Int64.Type}}, "en-US")
in
    Typed
