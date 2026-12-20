let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_analytical_limitations.csv"), [Delimiter=",", Columns=4, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Department", type text}, {"Issue", type text}, {"Status", type text}, {"RequiredForOperationalUse", type logical}}, "en-US")
in
    Typed
