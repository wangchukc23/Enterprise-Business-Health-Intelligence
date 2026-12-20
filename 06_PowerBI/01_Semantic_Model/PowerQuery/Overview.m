let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_overview.csv"), [Delimiter=",", Columns=4, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Measure", type text}, {"Value", type text}, {"Unit", type text}, {"Qualification", type text}}, "en-US")
in
    Typed
