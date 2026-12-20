let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_feature_dictionary.csv"), [Delimiter=",", Columns=6, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Department", type text}, {"Feature", type text}, {"Role", type text}, {"Definition", type text}, {"AsOfVerified", type logical}, {"Approved", type logical}}, "en-US")
in
    Typed
