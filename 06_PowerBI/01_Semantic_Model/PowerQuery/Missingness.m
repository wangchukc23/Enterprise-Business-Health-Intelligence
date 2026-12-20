let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_missingness.csv"), [Delimiter=",", Columns=5, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Department", type text}, {"Field", type text}, {"SourceRows", Int64.Type}, {"Missing", Int64.Type}, {"InvalidNumeric", Int64.Type}}, "en-US")
in
    Typed
